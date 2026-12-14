import os
import shutil
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.receipts import storage

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PHOTOS = os.path.join(ROOT, "documents", "_extract", "p005", "real")
STAGE = os.path.join(storage.UPLOAD_ROOT, "_p005_real_photos")
PHOTO_NAMES = ["r01.jpg", "r02.jpg", "r03.jpg", "r04.jpg", "r05.jpg", "r06.jpg"]


class TestP005RealPhotos(unittest.TestCase):
    def setUp(self):
        os.makedirs(STAGE, exist_ok=True)
        self.staged = []
        self.stored = []
        for name in PHOTO_NAMES:
            target = os.path.join(STAGE, name)
            shutil.copyfile(os.path.join(PHOTOS, name), target)
            self.staged.append(target)

    def tearDown(self):
        for relative in self.stored:
            try:
                os.remove(storage.absolute_path(relative))
            except (OSError, storage.UploadError):
                pass
        for path in self.staged:
            try:
                os.remove(path)
            except OSError:
                pass
        try:
            os.rmdir(STAGE)
        except OSError:
            pass

    def test_real_photos_are_saved_inside_upload_root(self):
        upload_root = os.path.realpath(storage.UPLOAD_ROOT)
        for path in self.staged:
            with open(path, "rb") as image_file:
                image_bytes = image_file.read()
            relative, size, dimensions = storage.save_receipt_image(image_bytes)
            self.stored.append(relative)
            resolved = os.path.realpath(storage.absolute_path(relative))
            self.assertEqual(size, len(image_bytes))
            self.assertGreaterEqual(dimensions[0], 200)
            self.assertGreaterEqual(dimensions[1], 200)
            self.assertEqual(os.path.commonpath([upload_root, resolved]), upload_root)
            self.assertTrue(os.path.isfile(resolved))
            with open(resolved, "rb") as stored_file:
                self.assertEqual(stored_file.read(), image_bytes)

    def test_empty_bytes_raise_upload_error(self):
        with self.assertRaises(storage.UploadError):
            storage.save_receipt_image(b"")

    def test_random_non_image_bytes_raise_upload_error(self):
        with self.assertRaises(storage.UploadError):
            storage.save_receipt_image(b"random non-image bytes: \\x00\\xff\\x13")


if __name__ == "__main__":
    unittest.main()
