import io
import unittest

from PIL import Image

from phototrips.quality import measure_image


class QualityTests(unittest.TestCase):
    def jpeg(self, image):
        output=io.BytesIO();image.save(output,"JPEG");return output.getvalue()

    def test_measurements_are_bounded_and_deterministic(self):
        image=Image.new("RGB",(320,240),(128,128,128))
        first=measure_image(self.jpeg(image));second=measure_image(self.jpeg(image))
        self.assertEqual(first,second);self.assertTrue(0<=first["sharpness"]<=1);self.assertTrue(0<=first["exposure"]<=1);self.assertEqual(16,len(first["perceptual_hash"]))

    def test_extreme_dark_image_has_lower_exposure(self):
        balanced=measure_image(self.jpeg(Image.new("RGB",(320,240),(128,128,128))))
        dark=measure_image(self.jpeg(Image.new("RGB",(320,240),(0,0,0))))
        self.assertGreater(balanced["exposure"],dark["exposure"])


if __name__=="__main__":unittest.main()
