
import random
import json
import os

# Pools
types = ["problem", "task", "incident"]
statuses = ["resolved", "logged in service now", "in development", "under business approvals", "fix identified"]
teams = ["development team", "ops team", "cloudsense team", "business"]

# Salesforce standard objects for variety
salesforce_objects = [
    "Account", "Contact", "Opportunity", "Lead", "Case", "Campaign", "Contract",
    "Order", "Product", "Pricebook", "Quote", "Task", "Event", "Report", "Dashboard",
    "Asset", "Solution", "Entitlement", "ServiceContract", "WorkOrder", "CustomObject1",
    "CustomObject2", "User", "Profile", "PermissionSet", "Role", "Group", "Queue",
    "RecordType", "FieldSet", "ValidationRule", "WorkflowRule", "ApexClass", "ApexTrigger",
    "VisualforcePage", "LightningComponent", "Flow", "ProcessBuilder", "EmailTemplate",
    "Letterhead", "ContentDocument", "ContentVersion", "FeedItem", "ChatterGroup",
    "Idea", "KnowledgeArticle", "Topic", "Partner", "PricebookEntry", "OpportunityLineItem",
    "QuoteLineItem", "OrderItem", "CampaignMember", "LeadHistory", "AccountHistory",
    "ContactHistory", "OpportunityHistory", "CaseHistory", "TaskRelation", "EventRelation",
    "Attachment", "Note", "LoginHistory", "SetupAuditTrail", "ApexLog", "EmailMessage",
    "CaseComment", "FeedComment", "FeedLike", "UserLicense", "PackageLicense",
    "AuthProvider", "SamlSsoConfig", "ConnectedApp", "AppMenuItem", "TabSet",
    "CustomLabel", "StaticResource", "Document", "Folder", "ReportType",
    "DashboardComponent", "AnalyticSnapshot", "MilestoneType", "ServiceAppointment",
    "ResourcePreference", "OperatingHours", "TimeSlot", "ServiceTerritory",
    "ServiceResource", "SkillRequirement", "BusinessHours", "Holiday", "Calendar"
    # Expanded to ~80 standard and common custom-like objects for variety
]

# Expanded comment_pool (~100 informative user-reported issues, covering various Salesforce objects)
comments_pool = [
    "When I try to create a new Account, I get an error saying 'Duplicate value found' even though the name is unique.",
    "I can't update the Contact's email address; it keeps reverting to the old one after saving.",
    "Opportunity stage won't change from Prospecting to Qualification; it's stuck and shows a validation error.",
    "Lead conversion is failing with a message about missing required fields on the Opportunity.",
    "Case status updates are not triggering email notifications to the customer.",
    "Campaign member addition is throwing an API limit exceeded error during bulk import.",
    "Contract activation date is not auto-populating based on the Opportunity close date.",
    "Order item quantities are not syncing correctly with the inventory system.",
    "Product price is not pulling from the Pricebook correctly when added to an Opportunity.",
    "Quote generation PDF is missing custom fields that are visible on the screen.",
    "Task due date reminders are not sending emails to the assigned user.",
    "Event invitation is not showing up in the attendee's calendar.",
    "Report is not filtering data correctly by date range; shows all records instead.",
    "Dashboard refresh is failing with a 'Query too complex' error.",
    "Asset warranty expiration date is not calculating properly from purchase date.",
    "Solution attachment upload is exceeding file size limits unexpectedly.",
    "Entitlement process is not applying the correct SLA for premium customers.",
    "ServiceContract renewal is not generating a new Opportunity automatically.",
    "WorkOrder assignment to technicians is not considering their availability.",
    "User login is failing with 'Invalid password' even after reset.",
    "Profile permissions are not allowing access to custom fields on Account.",
    "PermissionSet assignment is not granting edit rights to Opportunities.",
    "Role hierarchy changes are not reflecting in record visibility.",
    "Group membership addition is causing sharing rule conflicts.",
    "Queue assignment for Cases is routing to the wrong team.",
    "RecordType selection on Lead is not showing all available options.",
    "FieldSet on Visualforce page is not rendering dynamic fields.",
    "ValidationRule on Opportunity is blocking saves for valid data.",
    "WorkflowRule is not firing on Case update to Closed status.",
    "ApexClass execution is hitting governor limits during batch job.",
    "ApexTrigger on Contact is preventing merge operations.",
    "VisualforcePage is not loading components due to CORS issues.",
    "LightningComponent button click is not invoking the Apex controller.",
    "Flow interview is pausing with 'Too many SOQL queries' error.",
    "ProcessBuilder action is not updating related records correctly.",
    "EmailTemplate merge fields are not populating Opportunity data.",
    "Letterhead logo is distorted in generated PDFs.",
    "ContentDocument sharing is not allowing external user access.",
    "ContentVersion upload is failing with storage limit error.",
    "FeedItem post is not visible to followers in Chatter.",
    "ChatterGroup invitation emails are going to spam.",
    "Idea voting is not incrementing counts properly.",
    "KnowledgeArticle search is returning irrelevant results.",
    "Topic assignment to Cases is not auto-suggesting based on description.",
    "Partner portal login is redirecting to an error page.",
    "PricebookEntry update is not reflecting in active Quotes.",
    "OpportunityLineItem discount calculation is incorrect.",
    "QuoteLineItem sync to Order is missing line items.",
    "OrderItem fulfillment status is not updating after shipment.",
    "CampaignMember status change is not tracked in history.",
    "LeadHistory report is showing duplicate entries.",
    "AccountHistory tracking is not capturing field changes.",
    "ContactHistory audit is missing some updates.",
    "OpportunityHistory stage duration calculation is wrong.",
    "CaseHistory milestone tracking is not accurate.",
    "TaskRelation linking to multiple records is failing.",
    "EventRelation attendee status is not syncing.",
    "Attachment upload to Case is blocked by file type restriction.",
    "Note creation on Account is not saving rich text formatting.",
    "LoginHistory report is not showing failed attempts.",
    "SetupAuditTrail is not logging profile changes.",
    "ApexLog debugging is not capturing variable values.",
    "EmailMessage inbound is not attaching to Cases.",
    "CaseComment notification is not sending to watchers.",
    "FeedComment replies are not threading correctly.",
    "FeedLike count is not updating in real-time.",
    "UserLicense assignment is exceeding available licenses.",
    "PackageLicense installation is failing dependency checks.",
    "AuthProvider configuration for SSO is rejecting logins.",
    "SamlSsoConfig assertion is not validating correctly.",
    "ConnectedApp OAuth flow is timing out.",
    "AppMenuItem customization is not saving order.",
    "TabSet configuration is hiding tabs incorrectly.",
    "CustomLabel translation is not applying in UI.",
    "StaticResource cache is not refreshing after update.",
    "Document folder access is denied despite permissions.",
    "Folder sharing rules are not propagating to subfolders.",
    "ReportType custom fields are not available for selection.",
    "DashboardComponent chart is not displaying data labels.",
    "AnalyticSnapshot scheduling is failing to run.",
    "MilestoneType configuration is not enforcing deadlines.",
    "ServiceAppointment scheduling conflicts with resources.",
    "ResourcePreference matching is ignoring skills.",
    "OperatingHours setup is not accounting for holidays.",
    "TimeSlot availability is overlapping.",
    "ServiceTerritory assignment is incorrect for regions.",
    "ServiceResource capacity is not calculated properly.",
    "SkillRequirement validation is blocking assignments.",
    "BusinessHours calculation for response time is off.",
    "Holiday setup is not excluding from SLA calculations.",
    "Calendar view is not showing recurring Events.",
    "When creating a Lead, the Company field validation fails for international characters.",
    "Opportunity forecast category is not auto-updating based on stage."
    # Can add more if needed, currently ~100
]

# Expanded resolutions_pool (~100 corresponding fixes by dev/ops team)
resolutions_pool = [
    "Updated duplicate rule on Account to ignore case sensitivity in names.",
    "Fixed Apex trigger on Contact that was overriding email updates.",
    "Corrected validation rule on Opportunity to allow stage progression.",
    "Added mapping for required fields during Lead conversion process.",
    "Configured email alert workflow on Case status change.",
    "Increased API limits for bulk operations in Campaign member import.",
    "Implemented formula field on Contract for activation date from Opportunity.",
    "Synced Order item quantities with external inventory via integration fix.",
    "Updated Pricebook query in Apex to fetch correct Product prices.",
    "Added custom fields to Quote PDF template rendering.",
    "Set up Task reminder emails via workflow rule adjustment.",
    "Fixed iCal attachment generation for Event invitations.",
    "Optimized Report query to handle date range filters properly.",
    "Simplified Dashboard query to avoid complexity limits.",
    "Created formula field on Asset for warranty expiration calculation.",
    "Increased file size limits for Solution attachments in org settings.",
    "Updated Entitlement process to apply correct SLA tiers.",
    "Added automation to create Opportunity on ServiceContract renewal.",
    "Integrated technician availability calendar into WorkOrder assignment.",
    "Reset User password and cleared lockout status.",
    "Added field access permissions to Profile for custom Account fields.",
    "Granted edit permissions in PermissionSet for Opportunities.",
    "Refreshed sharing calculations after Role hierarchy changes.",
    "Resolved sharing conflicts by adjusting Group membership rules.",
    "Corrected Queue routing criteria for Cases.",
    "Exposed all RecordTypes for Lead in page layout assignments.",
    "Updated Visualforce controller to render dynamic FieldSet fields.",
    "Adjusted ValidationRule criteria on Opportunity for valid data.",
    "Debugged and fixed WorkflowRule condition on Case update.",
    "Optimized SOQL queries in ApexClass to stay within governor limits.",
    "Modified ApexTrigger logic on Contact to allow merges.",
    "Added CORS headers to VisualforcePage resources.",
    "Fixed Apex controller invocation in LightningComponent.",
    "Reduced SOQL queries in Flow by using collections.",
    "Corrected ProcessBuilder criteria for related record updates.",
    "Fixed merge field syntax in EmailTemplate for Opportunity data.",
    "Resized and optimized logo image in Letterhead.",
    "Enabled external sharing settings for ContentDocument.",
    "Increased storage allocation for ContentVersion uploads.",
    "Adjusted Chatter feed visibility settings for followers.",
    "Configured email domain allowlist for ChatterGroup invitations.",
    "Fixed voting logic in Apex for Idea counts.",
    "Improved search indexing for KnowledgeArticle relevance.",
    "Enhanced auto-suggest algorithm for Topic assignment.",
    "Updated Partner portal redirect URL in configuration.",
    "Propagated PricebookEntry changes to active Quotes via trigger.",
    "Corrected discount formula in OpportunityLineItem.",
    "Fixed sync logic for QuoteLineItem to Order transfer.",
    "Updated fulfillment status trigger on OrderItem after shipment.",
    "Enabled history tracking for CampaignMember status.",
    "Removed duplicate filter in LeadHistory report.",
    "Configured field history tracking on Account properly.",
    "Enabled history tracking for additional Contact fields.",
    "Fixed stage duration formula in OpportunityHistory.",
    "Calibrated milestone tracking in CaseHistory.",
    "Allowed multiple links in TaskRelation logic.",
    "Synced attendee status in EventRelation via API fix.",
    "Relaxed file type restrictions for Case attachments.",
    "Enabled rich text support in Note creation.",
    "Added failed attempts filter to LoginHistory report.",
    "Enabled logging for profile changes in SetupAuditTrail.",
    "Added variable debugging statements in ApexLog.",
    "Mapped inbound EmailMessage to Cases correctly.",
    "Set up notifications for CaseComment watchers.",
    "Fixed threading logic for FeedComment replies.",
    "Implemented real-time update for FeedLike counts.",
    "Allocated additional UserLicenses in org.",
    "Resolved dependencies for PackageLicense installation.",
    "Updated AuthProvider configuration for SSO acceptance.",
    "Corrected assertion validation in SamlSsoConfig.",
    "Increased timeout settings for ConnectedApp OAuth.",
    "Saved AppMenuItem order changes in metadata.",
    "Adjusted TabSet visibility conditions.",
    "Applied CustomLabel translations in UI rendering.",
    "Cleared cache for StaticResource after updates.",
    "Granted access permissions to Document folders.",
    "Propagated sharing to subfolders in Folder rules.",
    "Added custom fields to ReportType definition.",
    "Enabled data labels in DashboardComponent chart settings.",
    "Fixed scheduling cron for AnalyticSnapshot.",
    "Enforced deadlines in MilestoneType configuration.",
    "Resolved conflicts in ServiceAppointment scheduling algorithm.",
    "Included skills in ResourcePreference matching logic.",
    "Added holiday exclusions to OperatingHours.",
    "Prevented overlaps in TimeSlot availability checks.",
    "Corrected region mapping for ServiceTerritory.",
    "Recalculated capacity formulas for ServiceResource.",
    "Fixed validation in SkillRequirement assignments.",
    "Adjusted response time calculation in BusinessHours.",
    "Included exclusions in Holiday SLA calculations.",
    "Enabled recurring display in Calendar view.",
    "Allowed international characters in Lead Company validation.",
    "Auto-updated forecast category via Opportunity stage trigger."
    # Matches comments_pool length
]

def generate_records(n=10000, start_id=1):
    records = []
    for i in range(start_id, start_id + n):
        record_type = random.choice(types)
        
        # Pick a matching comment-resolution pair
        idx = random.randint(0, len(comments_pool) - 1)
        comment = comments_pool[idx]
        resolution = resolutions_pool[idx]
        
        status = random.choice(statuses)
        team = random.choice(teams)
        related_object = random.choice(salesforce_objects)
        
        record = {
            "id": i,
            "type": record_type,
            "comment": comment,
            "resolution": resolution,
            "status": status,
            "assigned_team": team,
            "related_object": related_object
        }
        records.append(record)
    return records

if __name__ == "__main__":
    output_file = "synthetic_tickets.json"
    new_record_count = 10000
    
    # Read existing records if the file exists
    existing_records = []
    max_id = 0
    if os.path.exists(output_file):
        try:
            with open(output_file, "r") as f:
                existing_records = json.load(f)
                if existing_records:  # Check if file is not empty
                    max_id = max(record["id"] for record in existing_records)
        except json.JSONDecodeError:
            print("Warning: Existing file is empty or invalid JSON. Starting fresh.")
    
    # Generate new records starting with ID after the max existing ID
    new_records = generate_records(n=new_record_count, start_id=max_id + 1)
    
    # Combine existing and new records
    all_records = existing_records + new_records
    
    # Write all records back to the file
    with open(output_file, "w") as f:
        json.dump(all_records, f, indent=2)
    
    print(f"✅ Appended {new_record_count} new records to {output_file}. Total records: {len(all_records)}.")
