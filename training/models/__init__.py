from .signspeak_cnn import SignSpeakCNN
from .mobilenet_tiny import MobileNetTiny


def build_model(architecture: str, num_classes: int = 29, dropout: float = 0.2):
    """Factory function — returns an untrained model by architecture name."""
    if architecture == "signspeak_cnn":
        return SignSpeakCNN(num_classes=num_classes, dropout=dropout)
    elif architecture == "mobilenet_tiny":
        return MobileNetTiny(num_classes=num_classes, dropout=dropout)
    else:
        raise ValueError(f"Unknown architecture: {architecture!r}. Choose 'signspeak_cnn' or 'mobilenet_tiny'.")


__all__ = ["SignSpeakCNN", "MobileNetTiny", "build_model"]
