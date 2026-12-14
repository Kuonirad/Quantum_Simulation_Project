import pytest


def test_lstm_shape_device_and_gradient():
    torch = pytest.importorskip("torch")
    from quantum_simulation.qhr_model import QHRModel

    model = QHRModel(3, 4, 2).double()
    inputs = torch.ones(5, 6, 3, dtype=torch.float64, requires_grad=True)
    output = model(inputs)
    assert output.device == inputs.device
    assert output.shape == (5, 2)
    output.sum().backward()
    assert torch.isfinite(inputs.grad).all()
    with pytest.raises(ValueError):
        model(inputs[:, :0])
