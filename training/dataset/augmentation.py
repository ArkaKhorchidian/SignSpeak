"""Data augmentation pipeline for SignSpeak training.

IMPORTANT: Horizontal flip is intentionally excluded.
ASL letters are chirally distinct — J and Z involve directional motion,
and many static letters (e.g., d vs. b) are mirror images of each other.
"""

import random

import numpy as np
import torch
import torchvision.transforms as T
import torchvision.transforms.functional as TF


class GaussianNoise:
    """Add Gaussian noise to simulate OV2640 sensor noise."""

    def __init__(self, sigma_min: float = 0.01, sigma_max: float = 0.03):
        self.sigma_min = sigma_min
        self.sigma_max = sigma_max

    def __call__(self, tensor: torch.Tensor) -> torch.Tensor:
        sigma = random.uniform(self.sigma_min, self.sigma_max)
        noise = torch.randn_like(tensor) * sigma
        return torch.clamp(tensor + noise, 0.0, 1.0)

    def __repr__(self):
        return f"GaussianNoise(sigma_min={self.sigma_min}, sigma_max={self.sigma_max})"


def get_train_transforms(
    input_size: int = 96,
    rotation_degrees: float = 15.0,
    brightness_jitter: float = 0.2,
    contrast_jitter: float = 0.2,
    gaussian_noise_sigma_min: float = 0.01,
    gaussian_noise_sigma_max: float = 0.03,
    crop_scale_min: float = 0.80,
    crop_scale_max: float = 1.00,
    perspective_distortion: float = 0.10,
) -> T.Compose:
    """Return the full augmentation pipeline for training images.

    All transforms are applied to grayscale PIL images first, then
    converted to a normalized float tensor.

    NOTE: horizontal_flip is intentionally absent (ASL is chiral).
    """
    return T.Compose([
        T.Grayscale(num_output_channels=1),
        T.RandomRotation(degrees=rotation_degrees, fill=0),
        T.RandomResizedCrop(
            size=input_size,
            scale=(crop_scale_min, crop_scale_max),
            ratio=(0.9, 1.1),
            interpolation=T.InterpolationMode.BILINEAR,
        ),
        T.RandomPerspective(distortion_scale=perspective_distortion, p=0.5),
        T.ColorJitter(brightness=brightness_jitter, contrast=contrast_jitter),
        T.ToTensor(),                          # → [0, 1] float tensor
        GaussianNoise(gaussian_noise_sigma_min, gaussian_noise_sigma_max),
        T.Normalize(mean=[0.5], std=[0.5]),    # → [-1, 1]
    ])


def get_val_transforms(input_size: int = 96) -> T.Compose:
    """Minimal transforms for validation and test sets (no augmentation)."""
    return T.Compose([
        T.Grayscale(num_output_channels=1),
        T.Resize((input_size, input_size), interpolation=T.InterpolationMode.BILINEAR),
        T.ToTensor(),
        T.Normalize(mean=[0.5], std=[0.5]),
    ])


def get_inference_transforms(input_size: int = 96) -> T.Compose:
    """Transforms for on-device captured images (same as val, no normalization shift)."""
    return T.Compose([
        T.Resize((input_size, input_size), interpolation=T.InterpolationMode.BILINEAR),
        T.ToTensor(),
        T.Normalize(mean=[0.5], std=[0.5]),
    ])
