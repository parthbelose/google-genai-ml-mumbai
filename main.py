"""Main orchestrator with PDF processing."""

import os
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from crawlers.rbi_crawler import RBICrawler
from database.groups import get_groups_for_framework
from database.users import get_users_in_group
from analyzer.group_analyzer import GroupImpactAnalyzer
from analyzer.regulation_analyzer import RegulationAnalyzer
from notification.email_generator import generate_email
from notification.email_sender import send_email
from pdf_processor.interactive_pdf_processor import main as process_pdf_interactive


def save_audit_report(audit_report: str, org_name: str) -> Path:
    """Save audit report."""
    audit_dir = Path("audit_reports")
    audit_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{org_name.replace(' ', '_')}_{timestamp}.md"
    filepath = audit_dir / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(audit_report)
    
    print(f"      📄 Audit: {filename}")
    return filepath


def process_regulation(regulation):
    """Process regulation with group filtering."""
    print(f"\n{'='*80}")
    print(f"📋 PROCESSING: {regulation['title']}")
    print(f"{'='*80}")
    
    framework = regulation["framework"]
    print(f"\n🏷️  Framework: {framework}")
    
    # Step 1: Find affected groups
    print(f"\n{'─'*80}")
    print("STEP 1: Identifying Affected Groups")
    print(f"{'─'*80}")
    
    affected_groups = get_groups_for_framework(framework)
    
    if not affected_groups:
        print(f"\n✅ No groups subscribe to {framework}")
        return
    
    print(f"\n🎯 Found {len(affected_groups)} affected group(s):")
    for group in affected_groups:
        print(f"   • {group['name']} ({len(group['members'])} members)")
    
    # Initialize analyzers
    group_analyzer = GroupImpactAnalyzer()
    user_analyzer = RegulationAnalyzer()
    
    total_notifications = 0
    
    # Step 2: Process each group
    for group in affected_groups:
        print(f"\n{'─'*80}")
        print(f"STEP 2: Processing Group - {group['name']}")
        print(f"{'─'*80}")
        
        group_impact = group_analyzer.analyze_group_impact(regulation, group)
        
        if not group_impact["is_affected"]:
            continue
        
        group_members = get_users_in_group(group["group_key"])
        print(f"\n👥 Processing {len(group_members)} member(s):")
        
        # Step 3: Personalize for each member
        for idx, member in enumerate(group_members, 1):
            print(f"\n   [{idx}/{len(group_members)}] 🏢 {member['name']}")
            print(f"   {'┄'*70}")
            
            if framework not in member.get("modules", {}):
                print(f"      ⏭️  No {framework} modules")
                continue
            
            # Multi-agent analysis
            analysis, audit_report = user_analyzer.analyze_for_user(regulation, member)
            
            # Save audit
            save_audit_report(audit_report, member['name'])
            
            # Generate email
            print(f"      ✉️  Generating email...")
            email_content = generate_email(regulation, member, analysis, audit_report)
            
            # Send notification
            subject = f"[{group['notification_priority']}] {analysis['severity']}: {regulation['title']}"
            send_email(member['email'], subject, email_content)
            
            total_notifications += 1
            print(f"      ✅ Complete")
            
            time.sleep(1)
    
    print(f"\n{'='*80}")
    print(f"✅ Processing Complete - {total_notifications} notifications sent")
    print(f"{'='*80}\n")


def main():
    """Main monitoring cycle with PDF processing option."""
    print("\n" + "="*80)
    print("🚀 COMPLIANCEIQ - AI-POWERED COMPLIANCE MONITORING")
    print("="*80)
    
    # Ask about PDF processing
    print("\n📄 PDF Processing Options:")
    print("   1. Process new PDF from data/pdfs/")
    print("   2. Use web crawler (demo data)")
    print("   3. Skip and exit")
    
    choice = input("\nSelect option (1/2/3): ").strip()
    
    new_regulations = []
    
    if choice == '1':
        # PDF Processing Mode
        regulation = process_pdf_interactive()
        if regulation:
            new_regulations = [regulation]
        else:
            print("\n⏭️  No PDF processed")
            return
    
    elif choice == '2':
        # Web Crawler Mode
        print("\n🔍 Using web crawler...")
        crawler = RBICrawler()
        new_regulations = crawler.check_for_updates()
    
    else:
        print("\n👋 Exiting...")
        return
    
    if not new_regulations:
        print("\n✅ No regulations to process")
        return
    
    print(f"\n🆕 Processing {len(new_regulations)} regulation(s)")
    
    for idx, regulation in enumerate(new_regulations, 1):
        print(f"\n\n{'#'*80}")
        print(f"# REGULATION {idx}/{len(new_regulations)}")
        print(f"{'#'*80}")
        process_regulation(regulation)
    
    print("\n" + "="*80)
    print("🎉 MONITORING COMPLETE")
    print("="*80)
    print(f"\n📊 Summary:")
    print(f"   • Regulations Processed: {len(new_regulations)}")
    print(f"   • Email Previews: email_previews/")
    print(f"   • Audit Reports: audit_reports/")
    print(f"   • PDF Extracts: data/extracts/")


if __name__ == "__main__":
    if not os.getenv("GEMINI_API_KEY"):
        print("❌ Error: GEMINI_API_KEY not found in .env")
        exit(1)
    main()
