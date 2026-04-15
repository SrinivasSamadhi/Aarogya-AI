import os

def update_file(path, old, new):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        if new in content:
            print(f"Already updated {path}")
            return
        if old not in content:
            print(f"Could not find target in {path}")
            return
        updated = content.replace(old, new)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(updated)
        print(f"Updated {path}")
    except Exception as e:
        print(f"Error updating {path}: {e}")

def append_script(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        if 'js/notifications.js' in content:
            print(f"Script already in {path}")
            return
        
        # Insert before </body>
        if '</body>' in content:
            updated = content.replace('</body>', '  <script src="js/notifications.js"></script>\n</body>')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(updated)
            print(f"Appended script to {path}")
        else:
            print(f"No </body> in {path}")
    except Exception as e:
        print(f"Error appending script to {path}: {e}")

# Doctor Dashboard
doctor_path = r'd:\AarogyaAI\frontend\doctor-dashboard.html'
update_file(
    doctor_path, 
    'class="d-flex align-items-center gap-2"', 
    'class="d-flex align-items-center gap-2 user-info"'
)
append_script(doctor_path)

# Analytics
analytics_path = r'd:\AarogyaAI\frontend\analytics.html'
try:
    with open(analytics_path, 'r', encoding='utf-8') as f:
        analytics_content = f.read()

    # The whitespace might be tricky, so let's try to be flexible or just strict since view_file showed it
    # Line 115: "            <div>"
    # Line 116: "                <span class="me-3" id="userDisplay"></span>"
    
    target_analytics = '            <div>\n                <span class="me-3" id="userDisplay"></span>'
    replacement_analytics = '            <div class="user-info d-flex align-items-center">\n                <span class="me-3" id="userDisplay"></span>'

    if target_analytics in analytics_content:
        analytics_content = analytics_content.replace(target_analytics, replacement_analytics)
        with open(analytics_path, 'w', encoding='utf-8') as f:
            f.write(analytics_content)
        print("Updated analytics.html div")
    else:
        print(f"Could not find analytics div target. Checking content...")
        # Fallback: try to find just the div tag before userDisplay
        idx = analytics_content.find('<span class="me-3" id="userDisplay"></span>')
        if idx != -1:
             # Find preceding div
            start_div = analytics_content.rfind('<div>', 0, idx)
            if start_div != -1:
                print(f"Found div at {start_div}, replacing...")
                # We need to only replace THAT div
                analytics_content = analytics_content[:start_div] + '<div class="user-info d-flex align-items-center">' + analytics_content[start_div+5:]
                with open(analytics_path, 'w', encoding='utf-8') as f:
                    f.write(analytics_content)
                print("Updated analytics.html div (fallback)")
            else:
                print("Could not find preceding div")
        else:
            print("Could not find userDisplay span")

    append_script(analytics_path)

except Exception as e:
    print(f"Error handling analytics.html: {e}")
