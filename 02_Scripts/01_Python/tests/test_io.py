import sys
from pathlib import Path

# Make package importable when running tests from repo root
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import types

import pandas as pd
from necropolitica import io as nio


def make_fake_pyreadstat(chunks):
    mod = types.SimpleNamespace()

    def read_file_in_chunks(func, path, chunksize=None):
        for chunk in chunks:
            yield chunk

    def read_sav(path, **kw):
        # placeholder to satisfy caller signature
        return None

    mod.read_file_in_chunks = read_file_in_chunks
    mod.read_sav = read_sav
    return mod


def test_convert_sav_file_writes_parquet(tmp_path, monkeypatch):
    # Prepare a fake sav path (file need not be real because we patch reader)
    sav = tmp_path / "fake.sav"
    sav.write_text("fake")

    out = tmp_path / "out.parquet"

    # Create chunks: DataFrame objects
    df1 = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
    df2 = pd.DataFrame({"A": [3], "B": ["z"]})

    fake_pyreadstat = make_fake_pyreadstat([df1, df2])

    # Inject fake pyreadstat into sys.modules so that convert_sav_file's import uses it
    monkeypatch.setitem(sys.modules, "pyreadstat", fake_pyreadstat)

    # Run conversion
    rows = nio.convert_sav_file(sav, out, chunksize=10)

    # Validate
    assert rows == 3
    assert out.exists()

    df_out = pd.read_parquet(out)
    assert list(df_out.columns) == ["A", "B"] or set(["A", "B"]) <= set(df_out.columns)
    assert len(df_out) == 3


def test_convert_sav_dir_calls_each_file(tmp_path, monkeypatch):
    input_dir = tmp_path / "in"
    input_dir.mkdir()
    (input_dir / "one.sav").write_text("1")
    (input_dir / "two.sav").write_text("2")

    out_dir = tmp_path / "out"

    called = []

    def fake_convert_sav_file(sav_path, out_path, chunksize=100000):
        called.append((str(sav_path), str(out_path)))

    monkeypatch.setattr(nio, "convert_sav_file", fake_convert_sav_file)

    nio.convert_sav_dir(input_dir, out_dir, chunksize=10)

    # Ensure both files processed
    assert any("one.sav" in c[0] for c in called)
    assert any("two.sav" in c[0] for c in called)
    # Ensure outputs are in out_dir
    assert any(c[1].startswith(str(out_dir)) for c in called)
