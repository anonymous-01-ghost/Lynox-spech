import unittest

try:
    import torch
    from torch import nn
except ImportError:
    torch = None
    nn = None

if nn is not None:
    from tools.embedding_step_guard import (
        assert_embedding_gradients,
        assert_only_target_row_changed,
        snapshot_parameters,
    )


@unittest.skipIf(torch is None, "PyTorch is required for embedding guard tests")
class EmbeddingStepGuardTests(unittest.TestCase):
    def setUp(self):
        class TinyModel(nn.Module):
            def __init__(self):
                super().__init__()
                self.emb_g = nn.Embedding(4, 3)
                self.decoder = nn.Linear(3, 1)
        self.model = TinyModel()
        for parameter in self.model.decoder.parameters():
            parameter.requires_grad_(False)
        self.model.emb_g.weight.requires_grad_(True)

    def test_accepts_target_only_gradient_and_update(self):
        self.model.zero_grad(set_to_none=True)
        loss = self.model.emb_g.weight[2].square().sum()
        loss.backward()
        gradient_report = assert_embedding_gradients(self.model, 2)
        before = snapshot_parameters(self.model)
        optimizer = torch.optim.SGD([self.model.emb_g.weight], lr=0.1)
        optimizer.step()
        update_report = assert_only_target_row_changed(self.model, before, 2)
        self.assertTrue(gradient_report["target_gradient_nonzero"])
        self.assertTrue(update_report["only_target_embedding_row_changed"])

    def test_rejects_gradient_on_non_target_row(self):
        self.model.zero_grad(set_to_none=True)
        self.model.emb_g.weight.grad = torch.zeros_like(self.model.emb_g.weight)
        self.model.emb_g.weight.grad[1] = 1
        with self.assertRaisesRegex(RuntimeError, "Non-target"):
            assert_embedding_gradients(self.model, 2)

    def test_rejects_non_finite_gradient(self):
        self.model.zero_grad(set_to_none=True)
        self.model.emb_g.weight.grad = torch.zeros_like(self.model.emb_g.weight)
        self.model.emb_g.weight.grad[2, 0] = float("nan")
        with self.assertRaisesRegex(RuntimeError, "NaN or infinity"):
            assert_embedding_gradients(self.model, 2)

    def test_rejects_frozen_parameter_update(self):
        before = snapshot_parameters(self.model)
        with torch.no_grad():
            self.model.decoder.weight.add_(1)
        with self.assertRaisesRegex(RuntimeError, "Frozen parameters changed"):
            assert_only_target_row_changed(self.model, before, 2)


if __name__ == "__main__":
    unittest.main()
