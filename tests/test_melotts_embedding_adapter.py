"""Tests for MeloTTS persistent speaker-embedding adapter utilities."""
import tempfile
import unittest
from pathlib import Path

try:
    import torch
    from torch import nn
except ImportError:
    torch = None
    nn = None

if torch is not None:
    import importlib.util
    ROOT = Path(__file__).resolve().parents[1]
    MODULE_PATH = ROOT / "tools" / "melotts_embedding_adapter.py"
    SPEC = importlib.util.spec_from_file_location("melotts_adapter", MODULE_PATH)
    MODULE = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(MODULE)


FakeSynthesizerBase = nn.Module if nn is not None else object


@unittest.skipIf(torch is None, "PyTorch is an optional research dependency")
class MeloTtsEmbeddingAdapterTest(unittest.TestCase):
    class FakeSynthesizer(FakeSynthesizerBase):
        def __init__(self):
            super().__init__()
            self.emb_g = nn.Embedding(8, 256)
            self.decoder = nn.Linear(256, 32)

    def test_only_target_embedding_row_receives_gradient(self):
        model = self.FakeSynthesizer()
        source_before = model.emb_g.weight[0].detach().clone()
        other_before = model.emb_g.weight[2].detach().clone()
        decoder_before = model.decoder.weight.detach().clone()

        weight, hook = MODULE.configure_embedding_only(model, 0, 1)
        self.assertTrue(torch.equal(weight[1], source_before))
        self.assertEqual(
            [name for name, p in model.named_parameters() if p.requires_grad],
            ["emb_g.weight"],
        )

        loss = model.emb_g(torch.tensor([1, 2])).sum()
        optimizer = MODULE.build_embedding_optimizer(model, learning_rate=0.01)
        self.assertEqual(optimizer.param_groups[0]["weight_decay"], 0.0)
        loss.backward()
        self.assertTrue(torch.equal(weight.grad[0], torch.zeros_like(weight.grad[0])))
        self.assertTrue(torch.count_nonzero(weight.grad[1]).item() > 0)
        self.assertTrue(torch.equal(weight.grad[2], torch.zeros_like(weight.grad[2])))
        self.assertTrue(torch.equal(model.decoder.weight, decoder_before))
        self.assertTrue(torch.equal(weight[2], other_before))
        optimizer.step()
        self.assertTrue(torch.equal(weight[0], source_before))
        self.assertTrue(torch.equal(weight[2], other_before))
        hook.remove()

    def test_export_and_load_checks_base_identity(self):
        model = self.FakeSynthesizer()
        MODULE.configure_embedding_only(model, 0, 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "adapter.pt"
            MODULE.export_embedding_adapter(
                model, 1, path, "a" * 64, "b" * 64, "immutable-revision"
            )
            target = self.FakeSynthesizer()
            sid = MODULE.load_embedding_adapter(
                target, path, "a" * 64, "b" * 64, "immutable-revision"
            )
            self.assertEqual(sid, 1)
            self.assertTrue(torch.equal(target.emb_g.weight[1], model.emb_g.weight[1]))
            with self.assertRaisesRegex(ValueError, "base_checkpoint_sha256"):
                MODULE.load_embedding_adapter(
                    target, path, "c" * 64, "b" * 64, "immutable-revision"
                )

    def test_rejects_same_source_and_target(self):
        model = self.FakeSynthesizer()
        with self.assertRaisesRegex(ValueError, "different"):
            MODULE.configure_embedding_only(model, 2, 2)


if __name__ == "__main__":
    unittest.main()
