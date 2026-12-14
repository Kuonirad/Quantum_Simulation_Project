"""Optional untrained sequence regressor. It imposes no quantum constraints."""

from torch import nn


class QHRModel(nn.Module):
    """Map a batch of sequences to predictions using the last LSTM output."""

    def __init__(self, input_size, hidden_size, output_size):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, batch_first=True)
        self.fc = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        if x.ndim != 3 or not x.shape[1] or x.shape[2] != self.lstm.input_size:
            raise ValueError("Expected (batch, nonempty sequence, input_size)")
        outputs, _ = self.lstm(x)
        return self.fc(outputs[:, -1, :])
