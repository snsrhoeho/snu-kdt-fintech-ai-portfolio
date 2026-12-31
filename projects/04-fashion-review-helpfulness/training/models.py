"""
Text-only (DeBERTa-v3-small), image-only (DINOv2-small), and multimodal (GMU fusion, and a
Concat+MLP fusion baseline) models.

GMU formula (exact, from multimodal_deberta_dinov2_gmu_recommendation_20260911.md SS6):

    h_text  = tanh(W_text x_text + b_text)
    h_image = tanh(W_image x_image + b_image)
    z       = sigmoid(W_gate [x_text; x_image] + b_gate)
    h       = z (*) h_text + (1 - z) (*) h_image

x_text / x_image are the pooled encoder outputs (pre-fusion-projection), NOT already
projected to a shared space -- the gate is computed from the concatenation of the raw pooled
encoder outputs, and h_text/h_image are each independently projected+tanh'd to the shared
fusion_dim. This matches the formula as written (W_text, W_image, W_gate are three distinct,
separately-learned linear maps).
"""

from __future__ import annotations

import torch
import torch.nn as nn
from transformers import AutoModel

from .config import IMAGE_MODEL_REVISION, TEXT_MODEL_REVISION


def load_encoder(model_id: str, revision: str | None = None) -> nn.Module:
    """Load a pretrained encoder in float32. Some transformers versions default some
    checkpoints (e.g. DeBERTa-v3 family) to fp16 on load; forcing float32 here avoids a
    dtype mismatch against float32 projection/head Linear layers during backward.

    `revision` pins the exact HF Hub commit SHA to load (see config.TEXT_MODEL_REVISION /
    config.IMAGE_MODEL_REVISION) so every machine downloads the identical snapshot. Left
    optional (default None -> `main`) only so any caller that predates this pinning still
    works; every in-repo call site now passes the pinned revision explicitly."""
    try:
        return AutoModel.from_pretrained(model_id, revision=revision, dtype=torch.float32)
    except TypeError:
        return AutoModel.from_pretrained(model_id, revision=revision, torch_dtype=torch.float32)


def set_requires_grad(module: nn.Module, trainable: bool) -> None:
    for p in module.parameters():
        p.requires_grad = trainable


def pooled_cls(last_hidden_state: torch.Tensor) -> torch.Tensor:
    """First-token ([CLS]-equivalent) pooling, used for both DeBERTa and DINOv2 encoders
    here (both put a class/aggregate token at position 0 in last_hidden_state)."""
    return last_hidden_state[:, 0]


class TextOnlyClassifier(nn.Module):
    def __init__(self, model_id: str, dropout: float = 0.2, mlp_dim: int = 256, freeze_encoder: bool = True,
                 revision: str | None = TEXT_MODEL_REVISION, use_text_length: bool = False):
        super().__init__()
        self.encoder = load_encoder(model_id, revision=revision)
        set_requires_grad(self.encoder, not freeze_encoder)
        hidden = self.encoder.config.hidden_size
        self.mlp = nn.Sequential(
            nn.Linear(hidden, mlp_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
        )
        # Opt-in: when True, the scalar text_length_log1p feature (EDA_final_v2.md SS5-5,
        # r=0.155 with the target -- the strongest numeric correlate) is concatenated onto the
        # pooled MLP output right before the final linear layer, widening its input by 1.
        # Default False keeps every existing call site (optuna_search.py, smoke_test.py, and
        # any notebook that doesn't pass this) byte-for-byte unchanged.
        self.use_text_length = use_text_length
        self.classifier = nn.Linear(mlp_dim + 1 if use_text_length else mlp_dim, 1)

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor,
                text_length_log1p: torch.Tensor | None = None) -> torch.Tensor:
        out = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        pooled = pooled_cls(out.last_hidden_state)
        h = self.mlp(pooled)
        if self.use_text_length:
            if text_length_log1p is None:
                raise ValueError(
                    "TextOnlyClassifier(use_text_length=True) requires text_length_log1p at "
                    "forward time (see datasets.TextOnlyDataset / text_collate_fn)."
                )
            h = torch.cat([h, text_length_log1p.reshape(-1, 1).to(h.dtype)], dim=-1)
        return self.classifier(h).squeeze(-1)


class ImageOnlyClassifier(nn.Module):
    def __init__(self, model_id: str, dropout: float = 0.2, mlp_dim: int = 256, freeze_encoder: bool = True,
                 revision: str | None = IMAGE_MODEL_REVISION):
        super().__init__()
        self.encoder = load_encoder(model_id, revision=revision)
        set_requires_grad(self.encoder, not freeze_encoder)
        hidden = self.encoder.config.hidden_size
        self.mlp = nn.Sequential(
            nn.Linear(hidden, mlp_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
        )
        self.classifier = nn.Linear(mlp_dim, 1)

    def forward(self, pixel_values: torch.Tensor) -> torch.Tensor:
        out = self.encoder(pixel_values=pixel_values)
        pooled = pooled_cls(out.last_hidden_state)
        return self.classifier(self.mlp(pooled)).squeeze(-1)


class GMUFusion(nn.Module):
    """Implements the exact GMU formula from the design doc SS6."""

    def __init__(self, text_dim: int, image_dim: int, fusion_dim: int, dropout: float = 0.2):
        super().__init__()
        self.text_proj = nn.Linear(text_dim, fusion_dim)   # W_text, b_text
        self.image_proj = nn.Linear(image_dim, fusion_dim)  # W_image, b_image
        self.gate = nn.Linear(text_dim + image_dim, fusion_dim)  # W_gate, b_gate
        self.dropout = nn.Dropout(dropout)

    def forward(self, x_text: torch.Tensor, x_image: torch.Tensor):
        h_text = torch.tanh(self.text_proj(x_text))
        h_image = torch.tanh(self.image_proj(x_image))
        z = torch.sigmoid(self.gate(torch.cat([x_text, x_image], dim=-1)))
        h = z * h_text + (1 - z) * h_image
        return self.dropout(h), z  # z (gate) returned for SS6 gate analysis, not used in loss


class ConcatMLPFusion(nn.Module):
    """Concat+MLP fusion baseline (design doc SS4 "필수 비교와 공정성", variant "C"):
    concatenates the two RAW pooled encoder outputs (no per-modality projection, unlike
    GMU's h_text/h_image) and passes the concatenation through a 2-layer MLP to produce a
    fusion_dim-sized representation. This isolates "does gated combination (GMU) beat plain
    concatenation" from "does combining modalities at all help" (text_only/image_only).

    Parameter budget: to make the GMU vs. Concat+MLP comparison about the fusion *mechanism*
    rather than about one variant simply having a bigger fusion module, the hidden width of
    this 2-layer MLP is solved so this module's total parameter count matches GMUFusion's
    total parameter count for the same (text_dim, image_dim, fusion_dim), instead of hardcoding
    a specific hidden size. See `_solve_concat_mlp_hidden_dim` for the derivation.
    """

    def __init__(self, text_dim: int, image_dim: int, fusion_dim: int, dropout: float = 0.2):
        super().__init__()
        hidden_dim = _solve_concat_mlp_hidden_dim(text_dim, image_dim, fusion_dim)
        self.mlp = nn.Sequential(
            nn.Linear(text_dim + image_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, fusion_dim),
        )
        self.hidden_dim = hidden_dim  # exposed for verification/reporting

    def forward(self, x_text: torch.Tensor, x_image: torch.Tensor) -> torch.Tensor:
        return self.mlp(torch.cat([x_text, x_image], dim=-1))


def _gmu_fusion_param_count(text_dim: int, image_dim: int, fusion_dim: int) -> int:
    """Closed-form total parameter count of GMUFusion(text_dim, image_dim, fusion_dim):
    text_proj (text_dim*fusion_dim + fusion_dim) + image_proj (image_dim*fusion_dim +
    fusion_dim) + gate ((text_dim+image_dim)*fusion_dim + fusion_dim)."""
    weights = 2 * (text_dim + image_dim) * fusion_dim
    biases = 3 * fusion_dim
    return weights + biases


def _solve_concat_mlp_hidden_dim(text_dim: int, image_dim: int, fusion_dim: int) -> int:
    """Solve for the ConcatMLPFusion hidden width h such that its 2-layer MLP
    (Linear(text_dim+image_dim, h) -> ReLU -> Dropout -> Linear(h, fusion_dim)) has a total
    parameter count matching GMUFusion's, for a fair capacity comparison:

        params(h) = h*(text_dim + image_dim + 1) + h*fusion_dim + fusion_dim
                  = h*(text_dim + image_dim + 1 + fusion_dim) + fusion_dim

    Solving params(h) == gmu_params for h and rounding to the nearest int. Floored at
    fusion_dim so the hidden layer is never degenerately narrow if dims are unusual."""
    gmu_params = _gmu_fusion_param_count(text_dim, image_dim, fusion_dim)
    denom = text_dim + image_dim + 1 + fusion_dim
    hidden = round((gmu_params - fusion_dim) / denom)
    return max(hidden, fusion_dim)


class MultimodalConcatClassifier(nn.Module):
    """Concat+MLP multimodal baseline ("C" in the design doc's comparison table): same
    DeBERTa-v3-small + DINOv2-small encoders as MultimodalGMUClassifier, but fusion is plain
    concat -> MLP instead of GMU's gated combination. Used to isolate the value added by the
    learned gate itself (GMU) from the value of combining modalities at all (Concat+MLP vs.
    text_only/image_only)."""

    def __init__(
        self,
        text_model_id: str,
        image_model_id: str,
        fusion_dim: int = 256,
        dropout: float = 0.2,
        freeze_text_encoder: bool = True,
        freeze_image_encoder: bool = True,
        text_revision: str | None = TEXT_MODEL_REVISION,
        image_revision: str | None = IMAGE_MODEL_REVISION,
        use_text_length: bool = False,
    ):
        super().__init__()
        self.text_encoder = load_encoder(text_model_id, revision=text_revision)
        self.image_encoder = load_encoder(image_model_id, revision=image_revision)
        set_requires_grad(self.text_encoder, not freeze_text_encoder)
        set_requires_grad(self.image_encoder, not freeze_image_encoder)
        text_dim = self.text_encoder.config.hidden_size
        image_dim = self.image_encoder.config.hidden_size
        self.fusion = ConcatMLPFusion(text_dim, image_dim, fusion_dim, dropout=dropout)
        # See TextOnlyClassifier for the use_text_length rationale/default-compat contract.
        self.use_text_length = use_text_length
        self.classifier = nn.Linear(fusion_dim + 1 if use_text_length else fusion_dim, 1)

    def forward(self, input_ids, attention_mask, pixel_values, text_length_log1p: torch.Tensor | None = None):
        text_out = self.text_encoder(input_ids=input_ids, attention_mask=attention_mask)
        image_out = self.image_encoder(pixel_values=pixel_values)
        x_text = pooled_cls(text_out.last_hidden_state)
        x_image = pooled_cls(image_out.last_hidden_state)
        h = self.fusion(x_text, x_image)
        if self.use_text_length:
            if text_length_log1p is None:
                raise ValueError(
                    "MultimodalConcatClassifier(use_text_length=True) requires "
                    "text_length_log1p at forward time (see datasets.MultimodalDataset / "
                    "multimodal_collate_fn)."
                )
            h = torch.cat([h, text_length_log1p.reshape(-1, 1).to(h.dtype)], dim=-1)
        logits = self.classifier(h).squeeze(-1)
        # No gate to return (unlike GMU's z); keep the same 2-tuple shape as
        # MultimodalGMUClassifier so engine.forward_batch's `logits, _z = model(...)` unpacking
        # works unchanged for both multimodal kinds.
        return logits, None


class MultimodalGMUClassifier(nn.Module):
    def __init__(
        self,
        text_model_id: str,
        image_model_id: str,
        fusion_dim: int = 256,
        dropout: float = 0.2,
        freeze_text_encoder: bool = True,
        freeze_image_encoder: bool = True,
        text_revision: str | None = TEXT_MODEL_REVISION,
        image_revision: str | None = IMAGE_MODEL_REVISION,
        use_text_length: bool = False,
    ):
        super().__init__()
        self.text_encoder = load_encoder(text_model_id, revision=text_revision)
        self.image_encoder = load_encoder(image_model_id, revision=image_revision)
        set_requires_grad(self.text_encoder, not freeze_text_encoder)
        set_requires_grad(self.image_encoder, not freeze_image_encoder)
        text_dim = self.text_encoder.config.hidden_size
        image_dim = self.image_encoder.config.hidden_size
        self.fusion = GMUFusion(text_dim, image_dim, fusion_dim, dropout=dropout)
        # See TextOnlyClassifier for the use_text_length rationale/default-compat contract.
        self.use_text_length = use_text_length
        self.classifier = nn.Linear(fusion_dim + 1 if use_text_length else fusion_dim, 1)

    def forward(self, input_ids, attention_mask, pixel_values, text_length_log1p: torch.Tensor | None = None):
        text_out = self.text_encoder(input_ids=input_ids, attention_mask=attention_mask)
        image_out = self.image_encoder(pixel_values=pixel_values)
        x_text = pooled_cls(text_out.last_hidden_state)
        x_image = pooled_cls(image_out.last_hidden_state)
        h, z = self.fusion(x_text, x_image)
        if self.use_text_length:
            if text_length_log1p is None:
                raise ValueError(
                    "MultimodalGMUClassifier(use_text_length=True) requires "
                    "text_length_log1p at forward time (see datasets.MultimodalDataset / "
                    "multimodal_collate_fn)."
                )
            h = torch.cat([h, text_length_log1p.reshape(-1, 1).to(h.dtype)], dim=-1)
        logits = self.classifier(h).squeeze(-1)
        return logits, z


def build_model(model_kind: str, fusion_dim: int, dropout: float, freeze_encoders: bool,
                 text_model_id: str, image_model_id: str,
                 text_model_revision: str | None = TEXT_MODEL_REVISION,
                 image_model_revision: str | None = IMAGE_MODEL_REVISION,
                 use_text_length: bool = False) -> nn.Module:
    """`text_model_revision`/`image_model_revision` default to the pinned SHAs in config.py
    (config.TEXT_MODEL_REVISION / config.IMAGE_MODEL_REVISION) so every caller -- including
    existing notebook code that predates this pinning and calls build_model without these two
    arguments -- gets the pinned snapshot without needing to change its call site.

    `use_text_length` (default False) forwards to the opt-in text_length_log1p feature on
    TextOnlyClassifier/MultimodalGMUClassifier/MultimodalConcatClassifier -- see those classes'
    docstrings/comments. Ignored for `image_only`, which has no text input."""
    if model_kind == "text_only":
        return TextOnlyClassifier(text_model_id, dropout=dropout, mlp_dim=fusion_dim, freeze_encoder=freeze_encoders,
                                   revision=text_model_revision, use_text_length=use_text_length)
    if model_kind == "image_only":
        return ImageOnlyClassifier(image_model_id, dropout=dropout, mlp_dim=fusion_dim, freeze_encoder=freeze_encoders,
                                    revision=image_model_revision)
    if model_kind == "multimodal_gmu":
        return MultimodalGMUClassifier(
            text_model_id, image_model_id, fusion_dim=fusion_dim, dropout=dropout,
            freeze_text_encoder=freeze_encoders, freeze_image_encoder=freeze_encoders,
            text_revision=text_model_revision, image_revision=image_model_revision,
            use_text_length=use_text_length,
        )
    if model_kind == "multimodal_concat":
        return MultimodalConcatClassifier(
            text_model_id, image_model_id, fusion_dim=fusion_dim, dropout=dropout,
            freeze_text_encoder=freeze_encoders, freeze_image_encoder=freeze_encoders,
            text_revision=text_model_revision, image_revision=image_model_revision,
            use_text_length=use_text_length,
        )
    raise ValueError(f"Unknown model_kind: {model_kind!r}")
