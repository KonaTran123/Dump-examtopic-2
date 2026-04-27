import asyncio
import json
import re
from pathlib import Path
from typing import Optional, List, Dict
from urllib.parse import urljoin
import base64

from playwright.async_api import async_playwright, Browser, Page
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from PIL import Image as PILImage
import io
import requests


class ExamTopicsScraper:
    def __init__(self, proxy_url: Optional[str] = None):
        self.proxy_url = proxy_url
        self.session = requests.Session()
        self.hide_popup_script = """
        function injectPopupHidingStyle() {
            if (!document.getElementById('hide-popup-overlay-extension-style')) {
              const style = document.createElement('style');
              style.id = 'hide-popup-overlay-extension-style';
              style.textContent = `
                .popup-overlay.show {
                  display: none !important;
                }
              `;
              document.head.appendChild(style);
            }
          }

          injectPopupHidingStyle();

          const observer = new MutationObserver(injectPopupHidingStyle);
          observer.observe(document.documentElement, { childList: true, subtree: true });
        """

    async def scrape_page(self, page: Page, url: str) -> Dict:
        """Scrape a single exam question page"""
        await page.goto(url, wait_until="networkidle")
        
        # Inject popup hiding script
        await page.evaluate(self.hide_popup_script)
        await page.wait_for_timeout(1000)  # Wait for popup to hide
        
        # Click "Show Suggested Answer" button
        try:
            show_answer_button = page.locator("button:has-text('Show Suggested Answer')")
            if await show_answer_button.count() > 0:
                await show_answer_button.click()
                await page.wait_for_timeout(1000)
        except:
            pass

        # Extract question text
        question_text = ""
        try:
            # Get main question content
            question_elem = await page.query_selector(".exam-question-content")
            if question_elem:
                question_text = await question_elem.text_content()
            else:
                question_text = await page.locator("text=Actual exam question").text_content()
        except:
            pass

        # Extract answer options
        options = {}
        for letter in ['A', 'B', 'C', 'D']:
            try:
                option_text = await page.locator(f"text={letter}\\.").nth(0).text_content()
                options[letter] = option_text.strip() if option_text else ""
            except:
                options[letter] = ""

        # Extract suggested answer
        suggested_answer = ""
        try:
            suggested_elem = await page.query_selector(".suggested-answer, .answer-explanation")
            if suggested_elem:
                suggested_answer = await suggested_elem.text_content()
            else:
                # Try to find answer text
                answer_section = await page.query_selector("[class*='answer'], [class*='explanation']")
                if answer_section:
                    suggested_answer = await answer_section.text_content()
        except:
            pass

        # Extract images
        images = []
        try:
            img_elements = await page.query_selector_all("img[src*='examtopics'], img[alt*='exam']")
            for img in img_elements:
                src = await img.get_attribute("src")
                if src:
                    try:
                        # Download image
                        if src.startswith('http'):
                            img_data = self.session.get(src).content
                        else:
                            img_data = self.session.get(urljoin(url, src)).content
                        images.append(img_data)
                    except:
                        pass
        except:
            pass

        return {
            "url": url,
            "question": question_text.strip(),
            "options": options,
            "suggested_answer": suggested_answer.strip(),
            "images": images
        }

    def load_urls_from_file(self, filepath: str) -> List[str]:
        """Load URLs from the AI-102 Dump.txt file"""
        urls = []
        with open(filepath, 'r') as f:
            for line in f:
                match = re.search(r'https://www\.examtopics\.com/discussions/\S+', line)
                if match:
                    urls.append(match.group())
        return urls

    def create_pdf(self, data: List[Dict], output_path: str = "exam_questions.pdf"):
        """Create PDF from scraped data"""
        doc = SimpleDocTemplate(output_path, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=12,
            alignment=TA_CENTER,
        )
        
        question_style = ParagraphStyle(
            'QuestionStyle',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=6,
            textColor=colors.HexColor('#000000'),
        )
        
        answer_style = ParagraphStyle(
            'AnswerStyle',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=4,
            leftIndent=20,
            textColor=colors.HexColor('#333333'),
        )

        # Add title
        story.append(Paragraph("AI-102 Exam Questions & Answers", title_style))
        story.append(Spacer(1, 0.3*inch))

        for idx, item in enumerate(data, 1):
            try:
                # Question number and title
                story.append(Paragraph(f"<b>Question {idx}</b>", question_style))
                
                # Question content
                if item['question']:
                    story.append(Paragraph(f"<b>Question:</b> {item['question']}", answer_style))
                
                # Options
                for letter, option_text in item['options'].items():
                    if option_text:
                        story.append(Paragraph(f"<b>{letter}.</b> {option_text}", answer_style))
                
                # Suggested answer
                if item['suggested_answer']:
                    story.append(Paragraph(f"<b>Suggested Answer:</b> {item['suggested_answer']}", answer_style))
                
                # Images
                for img_data in item['images']:
                    try:
                        img = PILImage.open(io.BytesIO(img_data))
                        # Resize image if too large
                        img.thumbnail((6*inch, 4*inch), PILImage.Resampling.LANCZOS)
                        img_path = f"/tmp/exam_img_{idx}.png"
                        img.save(img_path)
                        story.append(Spacer(1, 0.1*inch))
                        story.append(Image(img_path, width=5*inch, height=3*inch))
                    except:
                        pass
                
                # URL reference
                story.append(Paragraph(f"<font size=8><i>Source: {item['url']}</i></font>", answer_style))
                
                # Page break between questions
                story.append(PageBreak())
                
            except Exception as e:
                print(f"Error processing question {idx}: {e}")
                continue

        # Build PDF
        doc.build(story)
        print(f"PDF created: {output_path}")

    async def scrape_all(self, urls: List[str], output_pdf: str = "exam_questions.pdf"):
        """Scrape all URLs and create PDF"""
        all_data = []
        
        async with async_playwright() as p:
            # Setup browser with optional proxy
            launch_args = {}
            if self.proxy_url:
                launch_args['proxy'] = {
                    'server': self.proxy_url
                }
            
            browser = await p.chromium.launch(**launch_args)
            context = await browser.new_context()
            page = await context.new_page()
            
            for idx, url in enumerate(urls, 1):
                print(f"Scraping {idx}/{len(urls)}: {url}")
                try:
                    data = await self.scrape_page(page, url)
                    all_data.append(data)
                except Exception as e:
                    print(f"Error scraping {url}: {e}")
                    continue
            
            await page.close()
            await context.close()
            await browser.close()
        
        # Create PDF
        self.create_pdf(all_data, output_pdf)
        return all_data


async def main():
    # Configuration
    DUMP_FILE = "AI-102 Dump.txt"
    PROXY_URL = None  # Set to your proxy URL if needed, e.g., "http://proxy.com:8080"
    OUTPUT_PDF = "AI-102_exam_answers.pdf"
    
    if not Path(DUMP_FILE).exists():
        print(f"Error: {DUMP_FILE} not found")
        return
    
    scraper = ExamTopicsScraper(proxy_url=PROXY_URL)
    urls = scraper.load_urls_from_file(DUMP_FILE)
    
    print(f"Found {len(urls)} URLs to scrape")
    print("Starting scraper...")
    
    # For testing, scrape first few URLs
    # Uncomment to test with all URLs: 
    # await scraper.scrape_all(urls, OUTPUT_PDF)
    
    # Test with first 2 URLs
    await scraper.scrape_all(urls[:2], OUTPUT_PDF)


if __name__ == "__main__":
    asyncio.run(main())
