"""Authority-ready complaint letters (Hindi + English).

The letter is *generated for a human to review and submit*. Sadak Mitra never
sends it automatically and is not an official government channel.
"""

from __future__ import annotations

from .models import Cluster, Report

CATEGORY_LABELS: dict[str, tuple[str, str]] = {
    # category -> (English, Hindi)
    "pothole": ("pothole on the road", "सड़क पर गड्ढा"),
    "broken_road": ("broken/damaged road surface", "टूटी हुई सड़क"),
    "waterlogging": ("waterlogging on the road", "सड़क पर जलभराव"),
    "streetlight": ("non-working street light", "बंद स्ट्रीट लाइट"),
    "dangerous_crossing": ("dangerous road crossing", "खतरनाक क्रॉसिंग"),
    "wrong_side_driving": ("wrong-side driving hotspot", "गलत दिशा में वाहन चलना"),
    "traffic_jam": ("recurring traffic jam point", "रोज़ लगने वाला ट्रैफिक जाम"),
    "broken_signal": ("non-working traffic signal", "खराब ट्रैफिक सिग्नल"),
    "garbage_blocking_road": ("garbage blocking the road", "सड़क पर फैला कचरा"),
    "other": ("road-related problem", "सड़क से जुड़ी समस्या"),
}


def complaint_letter(
    report: Report,
    cluster: Cluster | None = None,
    authority: str = "Municipal Corporation / Public Works Department",
    complainant_name: str = "[Your Name]",
    complainant_contact: str = "[Your phone / email]",
) -> str:
    english_label, hindi_label = CATEGORY_LABELS.get(
        report.category, CATEGORY_LABELS["other"]
    )
    location = report.location_name or "[location / landmark]"
    coordinates = (
        f"{report.latitude:.6f}, {report.longitude:.6f}"
        if report.has_coordinates
        else "[coordinates, if available]"
    )
    duplicate_line_en = ""
    duplicate_line_hi = ""
    if cluster is not None and cluster.count > 1:
        duplicate_line_en = (
            f"\nThis problem has been reported by {cluster.count} citizens "
            f"in total (cluster {cluster.cluster_id}), which shows it is "
            "affecting many people.\n"
        )
        duplicate_line_hi = (
            f"\nयह समस्या कुल {cluster.count} नागरिकों द्वारा रिपोर्ट की गई है "
            f"(समूह {cluster.cluster_id}), जिससे स्पष्ट है कि इससे कई लोग "
            "प्रभावित हो रहे हैं।\n"
        )

    return f"""To,
The Commissioner / Executive Engineer,
{authority}
[Office address]

Subject: Request for urgent repair/action - {english_label} at {location}
(Report ID: {report.id})

Respected Sir/Madam,

I wish to bring to your notice a {english_label} at {location}
(coordinates: {coordinates}), first reported on {report.timestamp}.
Severity assessed by our community reporting tool: {report.severity_score}/100
({report.severity_label}).

Description given by the reporter:
"{report.description}"
{duplicate_line_en}
This is causing daily difficulty and risk to pedestrians and vehicle users.
I request you to please inspect the site and take corrective action at the
earliest. Photographs/video evidence can be provided on request, with faces
and vehicle number plates blurred for privacy.

Thank you.

Yours faithfully,
{complainant_name}
{complainant_contact}
[Date]

----------------------------------------------------------------------

सेवा में,
आयुक्त / कार्यपालक अभियंता,
{authority}
[कार्यालय का पता]

विषय: {location} पर {hindi_label} की शीघ्र मरम्मत/कार्रवाई हेतु अनुरोध
(रिपोर्ट संख्या: {report.id})

महोदय/महोदया,

मैं आपका ध्यान {location} पर मौजूद {hindi_label} की ओर आकर्षित करना
चाहता/चाहती हूँ (निर्देशांक: {coordinates})। यह समस्या पहली बार
{report.timestamp} को रिपोर्ट की गई थी। हमारे सामुदायिक रिपोर्टिंग टूल के
अनुसार इसकी गंभीरता {report.severity_score}/100 ({report.severity_label}) है।

रिपोर्ट करने वाले नागरिक का विवरण:
"{report.description}"
{duplicate_line_hi}
इससे पैदल चलने वालों और वाहन चालकों को रोज़ कठिनाई और जोखिम हो रहा है।
अनुरोध है कि कृपया स्थल का निरीक्षण कर शीघ्र सुधारात्मक कार्रवाई करें।
माँगने पर फोटो/वीडियो प्रमाण उपलब्ध कराया जा सकता है, जिसमें गोपनीयता के
लिए चेहरे और वाहन नंबर प्लेट धुंधले किए गए होंगे।

धन्यवाद।

भवदीय,
{complainant_name}
{complainant_contact}
[दिनांक]
"""
