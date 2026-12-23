"""O que nunca pode entrar no repositório."""

import subprocess
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).parents[2]
FORBIDDEN = {
    ".pt",
    ".pth",
    ".onnx",
    ".safetensors",
    ".torchscript",
    ".jit",
    ".pem",
    ".key",
    ".jks",
    ".keystore",
    ".apk",
}
PHOTO = {".jpg", ".jpeg", ".heic", ".mp4", ".mov"}


def test_no_weights_keys_or_street_media():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True, text=True).stdout
    files = [PurePosixPath(f) for f in out.split("\0") if f]
    assert files
    for f in files:
        assert f.suffix.lower() not in FORBIDDEN, f
        assert f.name == ".env.example" or not f.name.startswith(".env"), f
        # Material de divulgação fica em docs/assets; qualquer outra foto ou vídeo é suspeita.
        allowed = f.is_relative_to("docs/assets") or str(f) == "docs/protocols/fixtures/captura-sintetica.jpg"
        assert f.suffix.lower() not in PHOTO or allowed, f


def test_internal_docs_are_not_published():
    """O GitHub Pages serve docs/ em público: pasta nova precisa ser liberada aqui ou excluída lá."""
    config = yaml.safe_load((ROOT / "docs/_config.yml").read_text(encoding="utf-8"))
    entries = {p.name for p in (ROOT / "docs").iterdir()} - {"_config.yml"}
    assert entries - set(config["exclude"]) == {"assets", "interactive"}
