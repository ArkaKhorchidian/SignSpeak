"""Lightweight CNN with depthwise-separable convolutions for ASL fingerspelling.

Architecture summary:
    Input:  1 × 96 × 96 (grayscale, normalized to [-1, 1])
    Block1: Conv(1→16, 3×3, stride=2) → BN → ReLU6          → 16 × 48 × 48
    Block2: DepthwiseSep(16→32,  stride=2)                   → 32 × 24 × 24
    Block3: DepthwiseSep(32→64,  stride=2)                   → 64 × 12 × 12
    Block4: DepthwiseSep(64→128, stride=2)                   → 128 × 6 × 6
    GAP → Dropout(0.2) → Linear(128, 29)

Target: <200K parameters, <100 KB INT8, ≥92% FP32 val accuracy.
"""

import torch
import torch.nn as nn


class DepthwiseSeparableConv(nn.Module):
    """Depthwise-separable convolution block: depthwise → BN → ReLU6 → pointwise → BN → ReLU6."""

    def __init__(self, in_channels: int, out_channels: int, stride: int = 1):
        super().__init__()
        self.depthwise = nn.Sequential(
            nn.Conv2d(
                in_channels, in_channels,
                kernel_size=3, stride=stride, padding=1,
                groups=in_channels, bias=False,
            ),
            nn.BatchNorm2d(in_channels),
            nn.ReLU6(inplace=True),
        )
        self.pointwise = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU6(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.pointwise(self.depthwise(x))


class SignSpeakCNN(nn.Module):
    """Primary model for on-device ASL fingerspelling recognition."""

    def __init__(self, num_classes: int = 29, dropout: float = 0.2):
        super().__init__()
        self.num_classes = num_classes

        self.block1 = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, stride=2, padding=1, bias=False),
            nn.BatchNorm2d(16),
            nn.ReLU6(inplace=True),
        )
        self.block2 = DepthwiseSeparableConv(16, 32, stride=2)
        self.block3 = DepthwiseSeparableConv(32, 64, stride=2)
        self.block4 = DepthwiseSeparableConv(64, 128, stride=2)

        self.gap = nn.AdaptiveAvgPool2d(1)
        self.dropout = nn.Dropout(p=dropout)
        self.classifier = nn.Linear(128, num_classes)

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, 0, 0.01)
                nn.init.zeros_(m.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.block1(x)   # 16 × 48 × 48
        x = self.block2(x)   # 32 × 24 × 24
        x = self.block3(x)   # 64 × 12 × 12
        x = self.block4(x)   # 128 × 6 × 6
        x = self.gap(x)      # 128 × 1 × 1
        x = x.flatten(1)     # 128
        x = self.dropout(x)
        return self.classifier(x)  # 29

    def count_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


if __name__ == "__main__":
    model = SignSpeakCNN(num_classes=29)
    dummy = torch.zeros(1, 1, 96, 96)
    out = model(dummy)
    print(f"Output shape: {out.shape}")
    print(f"Parameters: {model.count_parameters():,}")
