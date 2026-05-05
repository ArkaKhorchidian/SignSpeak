"""MobileNet-v2 backup architecture for ASL fingerspelling (width_mult=0.25).

Only use this if SignSpeakCNN fails to reach 88% INT8 accuracy.
Same input/output spec as SignSpeakCNN: 1×96×96 → 29 logits.
"""

import torch
import torch.nn as nn


def _make_divisible(v: float, divisor: int = 8, min_value: int = 8) -> int:
    new_v = max(min_value, int(v + divisor / 2) // divisor * divisor)
    if new_v < 0.9 * v:
        new_v += divisor
    return new_v


class InvertedResidual(nn.Module):
    """MobileNet-v2 inverted residual block."""

    def __init__(self, in_channels: int, out_channels: int, stride: int, expand_ratio: int):
        super().__init__()
        self.use_residual = stride == 1 and in_channels == out_channels
        hidden = int(round(in_channels * expand_ratio))

        layers = []
        if expand_ratio != 1:
            layers += [
                nn.Conv2d(in_channels, hidden, 1, bias=False),
                nn.BatchNorm2d(hidden),
                nn.ReLU6(inplace=True),
            ]
        layers += [
            nn.Conv2d(hidden, hidden, 3, stride=stride, padding=1, groups=hidden, bias=False),
            nn.BatchNorm2d(hidden),
            nn.ReLU6(inplace=True),
            nn.Conv2d(hidden, out_channels, 1, bias=False),
            nn.BatchNorm2d(out_channels),
        ]
        self.conv = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.use_residual:
            return x + self.conv(x)
        return self.conv(x)


class MobileNetTiny(nn.Module):
    """Width-multiplier=0.25 MobileNet-v2.

    Produces a ~70–90 KB INT8 model while maintaining good accuracy
    as a fallback if SignSpeakCNN underperforms.
    """

    # (expand_ratio, out_channels, num_blocks, stride)
    _STAGES = [
        (1, 16, 1, 1),
        (6, 24, 2, 2),
        (6, 32, 3, 2),
        (6, 64, 4, 2),
        (6, 96, 3, 1),
        (6, 160, 3, 2),
        (6, 320, 1, 1),
    ]

    def __init__(self, num_classes: int = 29, width_mult: float = 0.25, dropout: float = 0.2):
        super().__init__()
        self.num_classes = num_classes

        in_ch = _make_divisible(32 * width_mult)
        self.stem = nn.Sequential(
            nn.Conv2d(1, in_ch, 3, stride=2, padding=1, bias=False),
            nn.BatchNorm2d(in_ch),
            nn.ReLU6(inplace=True),
        )

        layers = []
        for exp, out, n, s in self._STAGES:
            out_ch = _make_divisible(out * width_mult)
            for i in range(n):
                layers.append(InvertedResidual(in_ch, out_ch, stride=s if i == 0 else 1, expand_ratio=exp))
                in_ch = out_ch
        self.features = nn.Sequential(*layers)

        last_ch = _make_divisible(1280 * width_mult)
        self.head_conv = nn.Sequential(
            nn.Conv2d(in_ch, last_ch, 1, bias=False),
            nn.BatchNorm2d(last_ch),
            nn.ReLU6(inplace=True),
        )
        self.gap = nn.AdaptiveAvgPool2d(1)
        self.dropout = nn.Dropout(p=dropout)
        self.classifier = nn.Linear(last_ch, num_classes)

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, 0, 0.01)
                nn.init.zeros_(m.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.stem(x)
        x = self.features(x)
        x = self.head_conv(x)
        x = self.gap(x).flatten(1)
        x = self.dropout(x)
        return self.classifier(x)

    def count_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


if __name__ == "__main__":
    model = MobileNetTiny(num_classes=29)
    dummy = torch.zeros(1, 1, 96, 96)
    out = model(dummy)
    print(f"Output shape: {out.shape}")
    print(f"Parameters: {model.count_parameters():,}")
