"""Interactive PDF processor for demo."""

from pathlib import Path
from pdf_processor.pdf_extractor import RealPDFExtractor
import sys


def main():
    """Interactive PDF processing."""
    
    print("\n" + "="*80)
    print("📄 PDF REGULATION PROCESSOR")
    print("="*80)
    
    extractor = RealPDFExtractor()
    
    # List available PDFs
    pdf_dir = Path("data/pdfs")
    pdf_dir.mkdir(parents=True, exist_ok=True)
    
    available_pdfs = list(pdf_dir.glob("*.pdf"))
    
    if not available_pdfs:
        print("\n⚠️  No PDFs found in data/pdfs/")
        print(f"   Please place PDF files in: {pdf_dir.absolute()}")
        return None
    
    print(f"\n📂 Found {len(available_pdfs)} PDF(s) in data/pdfs/:\n")
    
    for i, pdf in enumerate(available_pdfs, 1):
        size_mb = pdf.stat().st_size / (1024 * 1024)
        print(f"   {i}. {pdf.name} ({size_mb:.2f} MB)")
    
    print("\n" + "-"*80)
    
    # Ask user
    choice = input("\nProcess a new PDF? (Enter number or 'n' to skip): ").strip()
    
    if choice.lower() == 'n':
        print("\n⏭️  Skipping PDF processing")
        return None
    
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(available_pdfs):
            selected_pdf = available_pdfs[idx]
            
            print(f"\n✅ Selected: {selected_pdf.name}")
            
            # Process PDF
            regulation = extractor.process_pdf(selected_pdf)
            
            if regulation:
                print("\n" + "="*80)
                print("✅ PDF PROCESSED SUCCESSFULLY")
                print("="*80)
                print(f"\n📋 Regulation Details:")
                print(f"   • ID: {regulation['doc_id']}")
                print(f"   • Title: {regulation['title']}")
                print(f"   • Framework: {regulation['framework']}")
                print(f"   • Circular: {regulation.get('circular_number', 'N/A')}")
                print(f"   • Effective Date: {regulation['effective_date']}")
                print(f"\n📝 Summary:")
                print(f"   {regulation['summary'][:200]}...")
                print(f"\n🔑 Key Changes ({len(regulation['key_changes'])}):")
                for i, change in enumerate(regulation['key_changes'][:5], 1):
                    print(f"   {i}. {change[:100]}...")
                
                return regulation
            else:
                print("\n❌ Failed to process PDF")
                return None
        else:
            print("\n❌ Invalid selection")
            return None
            
    except ValueError:
        print("\n❌ Invalid input")
        return None


if __name__ == "__main__":
    regulation = main()
    
    if regulation:
        print("\n" + "="*80)
        print("✅ Ready to send to groups!")
        print("="*80)
