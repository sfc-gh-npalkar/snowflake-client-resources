"""Generate the sample documents used by the notebook.

All content is fictional. Run from the guide folder:
    uv run --with reportlab --with pillow python scripts/make_sample_documents.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

OUT = Path(__file__).resolve().parent.parent / "sample_documents"
OUT.mkdir(exist_ok=True)
styles = getSampleStyleSheet()


def build_pdf(name, title, pages):
    """pages: list of lists of (kind, value) where kind is h, p or table."""
    doc = SimpleDocTemplate(str(OUT / name), pagesize=letter)
    story = [Paragraph(title, styles["Title"])]
    for i, page in enumerate(pages):
        for kind, value in page:
            if kind == "h":
                story.append(Paragraph(value, styles["Heading2"]))
            elif kind == "p":
                story.append(Paragraph(value, styles["BodyText"]))
            elif kind == "table":
                story.append(Table(value, hAlign="LEFT"))
            story.append(Spacer(1, 8))
        if i < len(pages) - 1:
            story.append(PageBreak())
    doc.build(story)


build_pdf(
    "residential_lending_policy.pdf",
    "Residential Lending Policy (Sample Community Bank)",
    [
        [
            ("h", "1. Purpose and scope"),
            ("p", "This policy governs owner-occupied residential mortgage lending, including purchase, "
                  "rate-and-term refinance, and cash-out refinance loans originated by any branch."),
            ("h", "2. Loan-to-value limits"),
            ("table", [["Loan type", "Maximum LTV"],
                       ["Purchase, primary residence", "95%"],
                       ["Rate-and-term refinance", "90%"],
                       ["Cash-out refinance", "80%"],
                       ["Second home", "85%"],
                       ["Investment property (1-4 units)", "75%"]]),
            ("p", "Loans above 80% LTV require private mortgage insurance unless the borrower qualifies "
                  "for the community homebuyer program described in section 6."),
        ],
        [
            ("h", "3. Debt-to-income"),
            ("p", "The maximum back-end debt-to-income ratio is 43%. A ratio up to 45% may be approved by "
                  "the Senior Credit Officer when the borrower has at least six months of reserves and a "
                  "credit score of 720 or higher."),
            ("h", "4. Credit score"),
            ("p", "The minimum credit score is 640. Applicants between 620 and 639 may be considered only "
                  "through the exception process in section 7."),
            ("h", "5. Appraisals"),
            ("p", "A full interior appraisal is required for all loans above $400,000. Desktop appraisals "
                  "are permitted for refinances at or below 70% LTV."),
        ],
        [
            ("h", "6. Community homebuyer program"),
            ("p", "First-time homebuyers with household income at or below 100% of area median income may "
                  "borrow up to 97% LTV without private mortgage insurance, with a 3% down payment that may "
                  "come from a documented gift."),
            ("h", "7. Policy exceptions"),
            ("p", "Exceptions must be documented on the exception form, approved by the Senior Credit "
                  "Officer, and reported to the Loan Committee monthly. Exceptions may not exceed 5% of "
                  "quarterly residential originations by count."),
        ],
    ],
)

build_pdf(
    "deposit_fee_schedule.pdf",
    "Deposit Account Fee Schedule (Sample Community Bank)",
    [
        [
            ("h", "Checking accounts"),
            ("table", [["Account", "Monthly fee", "How to waive"],
                       ["Everyday Checking", "$8", "$1,500 daily balance or $500 direct deposit"],
                       ["Premier Checking", "$20", "$15,000 combined balances"],
                       ["Student Checking", "$0", "Under age 25"]]),
            ("h", "Overdraft and returned items"),
            ("p", "Overdraft fee: $30 per item, maximum three per day. No fee is charged when the account is "
                  "overdrawn by $50 or less at end of day. Returned item fee: $30."),
        ],
        [
            ("h", "Other services"),
            ("table", [["Service", "Fee"],
                       ["Outgoing domestic wire", "$25"],
                       ["Outgoing international wire", "$45"],
                       ["Incoming wire", "$10"],
                       ["Stop payment", "$32"],
                       ["Cashier's check", "$8"],
                       ["Non-network ATM withdrawal", "$3"]]),
            ("p", "Fees are subject to change with 30 days written notice."),
        ],
    ],
)

build_pdf(
    "account_opening_faq.pdf",
    "Account Opening FAQ (Sample Community Bank)",
    [
        [
            ("h", "What do I need to open an account?"),
            ("p", "A government-issued photo ID, your Social Security number or ITIN, and proof of address "
                  "dated within the last 60 days."),
            ("h", "What is the minimum opening deposit?"),
            ("p", "$25 for Everyday Checking and savings accounts, $100 for Premier Checking, and $1,000 for "
                  "certificates of deposit."),
            ("h", "Can I open an account online?"),
            ("p", "Yes, for individual checking and savings accounts. Business and trust accounts must be "
                  "opened at a branch."),
            ("h", "How long until my debit card arrives?"),
            ("p", "Debit cards arrive by mail in 7 to 10 business days. Instant-issue cards are available "
                  "at any branch."),
        ]
    ],
)

# A "scanned" loan exception memo: a rendered image with slight rotation and blur, to exercise OCR.
W, H = 1700, 2200
img = Image.new("L", (W, H), 250)
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New.ttf", 38)
    bold = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New Bold.ttf", 48)
except OSError:
    font = bold = ImageFont.load_default()
lines = [
    ("LOAN POLICY EXCEPTION MEMO", bold),
    ("", font),
    ("Date: 2026-10-14", font),
    ("Loan number: RL-20418", font),
    ("Branch: Riverside", font),
    ("Loan type: Cash-out refinance", font),
    ("", font),
    ("Exception requested:", font),
    ("  Loan-to-value of 84% exceeds the 80% policy", font),
    ("  maximum for cash-out refinance (section 2).", font),
    ("", font),
    ("Compensating factors:", font),
    ("  - Credit score 768", font),
    ("  - 14 months of reserves", font),
    ("  - 11 years with current employer", font),
    ("", font),
    ("Decision: APPROVED", bold),
    ("Approved by: Senior Credit Officer", font),
    ("Reported to Loan Committee: November 2026", font),
]
y = 160
for text, f in lines:
    draw.text((140, y), text, fill=20, font=f)
    y += 78
img = img.rotate(1.2, fillcolor=250, expand=False).filter(ImageFilter.GaussianBlur(0.8))
img.save(OUT / "scanned_exception_memo.png")

print("wrote", sorted(p.name for p in OUT.iterdir()))
