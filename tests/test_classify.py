import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sadak_mitra.classify import classify, detect_language


class TestClassifyLanguages(unittest.TestCase):
    def test_english_pothole(self):
        result = classify("Big pothole near the school gate, dangerous for children")
        self.assertEqual(result.category, "pothole")
        self.assertEqual(result.language, "en")
        self.assertTrue(result.vulnerable_location)
        self.assertGreaterEqual(result.severity_score, 60)

    def test_hindi_devanagari(self):
        result = classify("स्कूल के पास सड़क पर गड्ढा है, कल एक आदमी गिर गया")
        self.assertEqual(result.category, "pothole")
        self.assertEqual(result.language, "hi")
        self.assertTrue(result.location_hints)
        self.assertIn("कल", result.time_hints)

    def test_hinglish(self):
        result = classify("hospital ke saamne signal kharab hai, turant dekho")
        self.assertEqual(result.category, "broken_signal")
        self.assertEqual(result.language, "hinglish")
        self.assertTrue(result.vulnerable_location)

    def test_odia_script(self):
        result = classify("ବଜାର ପାଖରେ ରାସ୍ତାରେ ପାଣି ଜମିଛି")
        self.assertEqual(result.category, "waterlogging")
        self.assertEqual(result.language, "or")

    def test_odia_transliteration(self):
        result = classify("bus stand paakhare street light jaluni, andhara achi")
        self.assertEqual(result.category, "streetlight")

    def test_wrong_side_hindi(self):
        result = classify("चौराहे पर उल्टी दिशा में गाड़ी आती है, रोज़ दुर्घटना का डर है")
        self.assertEqual(result.category, "wrong_side_driving")
        self.assertEqual(result.severity_label, "critical")

    def test_garbage_odia(self):
        result = classify("ରାସ୍ତାରେ ଅଳିଆ ଗଦା ହୋଇଛି")
        self.assertEqual(result.category, "garbage_blocking_road")

    def test_unknown_text_is_other(self):
        result = classify("the weather is pleasant today")
        self.assertEqual(result.category, "other")
        self.assertEqual(result.confidence, 0.0)

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            classify("   ")

    def test_severity_explanation_present(self):
        result = classify("dangerous crossing, children cross daily, urgent")
        self.assertEqual(result.category, "dangerous_crossing")
        self.assertTrue(any("base severity" in line for line in result.explanation))
        self.assertLessEqual(result.severity_score, 100)

    def test_language_detection(self):
        self.assertEqual(detect_language("सड़क खराब है"), "hi")
        self.assertEqual(detect_language("ରାସ୍ତା ଖରାପ"), "or")
        self.assertEqual(detect_language("sadak kharab hai, bahut dikkat hai"), "hinglish")


if __name__ == "__main__":
    unittest.main()
