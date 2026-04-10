import os
import sys
import tempfile

import pytest
from PIL import Image

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture
def temp_dir():
    d = tempfile.mkdtemp(prefix="test_reels_")
    yield d
    import shutil
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def test_image_path(temp_dir):
    """Create a small test image and return its path."""
    path = os.path.join(temp_dir, "test.jpg")
    img = Image.new("RGB", (800, 600), "#e94560")
    img.save(path)
    return path


@pytest.fixture
def test_image_square(temp_dir):
    """Create a square test image."""
    path = os.path.join(temp_dir, "square.jpg")
    img = Image.new("RGB", (500, 500), "#0f3460")
    img.save(path)
    return path


@pytest.fixture
def test_image_tall(temp_dir):
    """Create a tall/portrait test image."""
    path = os.path.join(temp_dir, "tall.jpg")
    img = Image.new("RGB", (400, 900), "#2ed573")
    img.save(path)
    return path
