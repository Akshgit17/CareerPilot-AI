import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.interview import StructuredResumeSchema


def _esc(value: str | None) -> str:
    return escape(str(value or ""))


def build_resume_pdf(resume_data: StructuredResumeSchema) -> bytes:
    """
    Deterministically builds an ATS-friendly single-column vector PDF using ReportLab.
    All text is XML-escaped before rendering so untrusted resume text cannot inject tags.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
        title=resume_data.fullName or "Candidate Resume",
    )

    base = getSampleStyleSheet()
    navy = colors.HexColor("#1e3a8a")
    slate = colors.HexColor("#0f172a")
    muted = colors.HexColor("#4b5563")
    body_color = colors.HexColor("#1f2937")

    name_style = ParagraphStyle(
        "ResumeName",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=22,
        alignment=TA_CENTER,
        textColor=slate,
        spaceAfter=2,
    )
    headline_style = ParagraphStyle(
        "ResumeHeadline",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        alignment=TA_CENTER,
        textColor=navy,
        spaceAfter=2,
    )
    contact_style = ParagraphStyle(
        "ResumeContact",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        alignment=TA_CENTER,
        textColor=muted,
        spaceAfter=6,
    )
    section_title_style = ParagraphStyle(
        "SectionTitle",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=12,
        textColor=slate,
        spaceBefore=7,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "ResumeBody",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=body_color,
        spaceAfter=2,
    )
    entry_left_style = ParagraphStyle(
        "EntryLeft",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.2,
        leading=11.5,
        textColor=slate,
    )
    entry_right_style = ParagraphStyle(
        "EntryRight",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        alignment=TA_RIGHT,
        textColor=muted,
    )
    tech_style = ParagraphStyle(
        "TechStack",
        parent=base["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=11,
        textColor=muted,
        spaceAfter=2,
    )
    bullet_style = ParagraphStyle(
        "ResumeBullet",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=11.5,
        leftIndent=10,
        firstLineIndent=-7,
        textColor=body_color,
        spaceAfter=1.5,
    )

    story = []

    # Header
    story.append(Paragraph(_esc(resume_data.fullName), name_style))
    if resume_data.headline:
        story.append(Paragraph(_esc(resume_data.headline), headline_style))

    contact = resume_data.contact
    contact_parts = [
        _esc(v)
        for v in [
            contact.email,
            contact.phone,
            contact.location,
            contact.github,
            contact.linkedin,
            contact.portfolio,
        ]
        if v
    ]
    if contact_parts:
        story.append(Paragraph(" &nbsp;|&nbsp; ".join(contact_parts), contact_style))

    def add_section_header(title: str):
        story.append(Paragraph(_esc(title.upper()), section_title_style))
        story.append(HRFlowable(width="100%", thickness=1, color=navy, spaceBefore=0, spaceAfter=4))

    def add_header_row(left_html: str, right_text: str):
        row = Table(
            [[Paragraph(left_html, entry_left_style), Paragraph(_esc(right_text), entry_right_style)]],
            colWidths=[doc.width * 0.74, doc.width * 0.26],
        )
        row.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 1),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(row)

    # Summary
    if resume_data.summary:
        add_section_header("Summary")
        story.append(Paragraph(_esc(resume_data.summary), body_style))

    # Skills
    valid_skills = [g for g in resume_data.skillGroups if g.items]
    if valid_skills:
        add_section_header("Technical Skills")
        for group in valid_skills:
            items_text = ", ".join(_esc(item) for item in group.items)
            story.append(Paragraph(f"<b>{_esc(group.category)}:</b> {items_text}", body_style))

    # Experience
    if resume_data.experience:
        add_section_header("Experience")
        for exp in resume_data.experience:
            add_header_row(f"{_esc(exp.role)} — {_esc(exp.company)}", exp.duration)
            for b in exp.bullets:
                story.append(Paragraph(f"&bull; {_esc(b)}", bullet_style))
            story.append(Spacer(1, 2))

    # Projects
    if resume_data.projects:
        add_section_header("Projects")
        for proj in resume_data.projects:
            add_header_row(_esc(proj.name), proj.duration)
            if proj.techStack:
                story.append(Paragraph(_esc(", ".join(proj.techStack)), tech_style))
            for b in proj.bullets:
                story.append(Paragraph(f"&bull; {_esc(b)}", bullet_style))
            story.append(Spacer(1, 2))

    # Education
    if resume_data.education:
        add_section_header("Education")
        for edu in resume_data.education:
            score_part = f" ({_esc(edu.score)})" if edu.score else ""
            add_header_row(f"{_esc(edu.degree)} — {_esc(edu.institution)}{score_part}", edu.duration)

    # Certifications
    if resume_data.certifications:
        add_section_header("Certifications & Achievements")
        for cert in resume_data.certifications:
            story.append(Paragraph(f"&bull; {_esc(cert)}", bullet_style))

    doc.build(story)
    return buffer.getvalue()
