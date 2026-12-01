# 02 — Python Foundations Used in PhytoQ

Every concept below appears directly in PhytoQ's codebase:

1. **Functions & Type Hints (`src/evaluation/metrics.py:18`):**
   - `def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:`
   - *Why:* Type hints document expected NumPy array inputs and float output without changing runtime behavior.
2. **Dataclasses (`src/data/sequence_builder.py:12`):**
   - `@dataclass(frozen=True) class CausalSequenceItem:` stores immutable sequence metadata (`sample_id`, `frame_sample_ids`, `dt_hours_before_t0`).
   - *Common mistake:* Trying to mutate a `frozen=True` dataclass raises `FrozenInstanceError`.
3. **Classes & Inheritance (`src/models/deep_models.py:14`):**
   - `class WeatherSequenceEncoder(nn.Module):` inherits PyTorch's `nn.Module`, calls `super().__init__()`, and implements `forward(self, w_seq)`.
4. **Dictionaries, Lists & Comprehensions (`src/pipeline.py:40`):**
   - Building `track_a_out[name] = df_p[...].to_dict("records")` and `[float(x) for x in ...]`.
5. **Pathlib (`pathlib.Path`) for Cross-Platform Windows Paths (`src/pipeline.py:32`):**
   - `base / "data/processed/phase4/phase4_sample_manifest.csv"` safely joins paths on Windows without backslash bugs.
6. **Exceptions & Validation (`src/data/sequence_builder.py:40`):**
   - `raise ValueError(...)` immediately halts execution if a leaf spans multiple splits or violates `t <= t0`.
7. **CLI (`argparse`), JSON, CSV, NumPy, Pandas, Pytest:**
   - `argparse` powers `src/pipeline.py` and `src/field_data/cli.py` (`26` subcommands); `pandas` reads manifests; `pytest` verifies invariants in `tests/`.

**Practice Exercise:** Open `src/data/sequence_builder.py` lines `73–88` and trace what `pad_sequence_metadata` returns when `len(item.frame_image_paths) == 2` and `max_frames == 4`.
