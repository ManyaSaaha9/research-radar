from typing import List
import fitz  # PyMuPDF

from app.schemas.proposals import ProjectProposalResponse


def build_proposal_pdf_bytes(proposal: ProjectProposalResponse) -> bytes:
    """Render a structured ProjectProposalResponse into a clean multi-page PDF using PyMuPDF."""
    doc = fitz.open()
    page_w, page_h = 595, 842  # A4 portrait
    margin = 48
    max_width = page_w - 2 * margin
    y = margin

    page = doc.new_page(width=page_w, height=page_h)

    def ensure_space(needed_height: float):
        nonlocal page, y
        if y + needed_height > page_h - margin:
            page = doc.new_page(width=page_w, height=page_h)
            y = margin

    def write_wrapped(text: str, fontsize: float = 10.5, bold: bool = False, color=(0.12, 0.16, 0.23), spacing: float = 6):
        nonlocal page, y
        fontname = "helv" if not bold else "hebo"
        words = text.replace("\r\n", "\n").split("\n")
        line_height = fontsize * 1.4

        for para in words:
            if not para.strip():
                y += line_height * 0.5
                continue
            current_line = ""
            for word in para.split(" "):
                candidate = f"{current_line} {word}".strip()
                if fitz.get_text_length(candidate, fontname=fontname, fontsize=fontsize) <= max_width:
                    current_line = candidate
                else:
                    ensure_space(line_height)
                    page.insert_text((margin, y + fontsize), current_line, fontname=fontname, fontsize=fontsize, color=color)
                    y += line_height
                    current_line = word
            if current_line:
                ensure_space(line_height)
                page.insert_text((margin, y + fontsize), current_line, fontname=fontname, fontsize=fontsize, color=color)
                y += line_height
        y += spacing

    def write_section(heading: str, body: str | List[str]):
        ensure_space(34)
        write_wrapped(heading, fontsize=12, bold=True, color=(0.39, 0.40, 0.95), spacing=3)
        if isinstance(body, list):
            for idx, item in enumerate(body, start=1):
                write_wrapped(f"{idx}. {item}", fontsize=10, spacing=3)
        else:
            write_wrapped(body, fontsize=10, spacing=6)

    # Header
    write_wrapped("RESEARCH RADAR — PROJECT PROPOSAL", fontsize=9, bold=True, color=(0.39, 0.40, 0.95), spacing=2)
    write_wrapped(proposal.project_title, fontsize=16, bold=True, color=(0.07, 0.09, 0.15), spacing=8)
    if proposal.is_demo_mode:
        write_wrapped(
            "[Generated in Demo Mode from extracted paper evidence and deterministic scoring]",
            fontsize=9,
            color=(0.55, 0.35, 0.05),
            spacing=8,
        )

    write_section("1. Abstract", proposal.abstract)
    write_section("2. Problem Statement", proposal.problem_statement)
    write_section("3. Existing System", proposal.existing_system)
    write_section("4. Existing System Limitations", proposal.existing_limitations)
    write_section("5. Proposed System", proposal.proposed_system)
    write_section("6. Objectives", proposal.objectives)
    write_section("7. Proposed Methodology", proposal.proposed_methodology)
    write_section("8. Technology Stack", ", ".join(proposal.technology_stack))
    write_section("9. Expected Outcomes", proposal.expected_outcomes)
    write_section("10. Implementation Roadmap", proposal.implementation_roadmap)
    write_section("11. Future Scope", proposal.future_scope)
    write_section("12. References (Uploaded Papers)", proposal.references)

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
