import urllib.request
import json
import re
import html
import sys
import time

BASE_URL = "https://www.cloudskillsboost.google"
PUBLIC_PATH_URL = "https://www.cloudskillsboost.google/paths/19"
OUTPUT_FILE = "syllabus.md"

def fetch_url(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            return response.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code} fetching {url}: {e.reason}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"Error fetching {url}: {e}", file=sys.stderr)
        return None

def extract_json_from_attribute(html_content, attribute="modules"):
    # Regex to find the attribute value. It might be single or double quoted.
    # We look for modules='...' or modules="..."
    pattern = re.compile(f"{attribute}=(['\"])(.*?)\\1", re.DOTALL)
    match = pattern.search(html_content)
    if match:
        json_str = match.group(2)
        # Unescape HTML entities (e.g. &quot; -> ")
        json_str = html.unescape(json_str)
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON from {attribute}: {e}", file=sys.stderr)
            return None
    return None

def main():
    target_url = sys.argv[1] if len(sys.argv) > 1 else PUBLIC_PATH_URL
    print(f"Attempting to fetch path: {target_url}...")

    path_html = fetch_url(target_url)

    if not path_html:
        print(f"Could not access {target_url}. Trying public fallback path: {PUBLIC_PATH_URL}", file=sys.stderr)
        target_url = PUBLIC_PATH_URL
        path_html = fetch_url(target_url)

    if not path_html:
        print("Could not access fallback path either. Exiting.", file=sys.stderr)
        return

    # The path page has a ql-contents-menu with 'modules' that lists the courses (as activities)
    # The structure on the path page seems to be:
    # modules = [ { steps: [ { activities: [ { title: "Course Name", href: "/paths/19/course_templates/..." } ] } ] } ]

    path_data = extract_json_from_attribute(path_html, "modules")

    if not path_data:
        print("Could not find modules data on path page.", file=sys.stderr)
        return

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("# Professional Cloud Developer Certification Learning Path (Syllabus)\n\n")
        f.write(f"Source URL: {target_url}\n\n")
        f.write("## Note on Content\n")
        f.write("> **Limitation**: Full lab text and video transcripts are protected content requiring a logged-in session. ")
        f.write("Authentication (Google Login/CAPTCHA) cannot be automated in this environment without user interaction. ")
        f.write("Therefore, this scrape provides the detailed syllabus structure, including module titles, activity types, and descriptions, which is publicly accessible.\n\n")
        f.write("---\n\n")

        # Iterate through the path structure to find courses
        course_count = 0
        for module in path_data:
            for step in module.get('steps', []):
                for activity in step.get('activities', []):
                    title = activity.get('title')
                    href = activity.get('href')
                    description = activity.get('description')

                    if not href or "course_templates" not in href:
                        continue

                    course_count += 1
                    full_course_url = BASE_URL + href
                    print(f"Processing Course {course_count}: {title} ({full_course_url})")

                    f.write(f"## Course {course_count}: {title}\n\n")
                    if description:
                        f.write(f"{description}\n\n")
                    f.write(f"**URL:** {full_course_url}\n\n")

                    # Now fetch the course page to get its syllabus
                    course_html = fetch_url(full_course_url)
                    if not course_html:
                        f.write("*Error fetching course content.*\n\n")
                        continue

                    # The course page also has a ql-contents-menu with 'modules'
                    # But here, 'modules' represents the sections of the course
                    course_modules = extract_json_from_attribute(course_html, "modules")

                    if not course_modules:
                        f.write("*Could not extract syllabus.*\n\n")
                        continue

                    for i, c_module in enumerate(course_modules, 1):
                        module_title = c_module.get('title', f"Module {i}")
                        f.write(f"### Module {i}: {module_title}\n\n")

                        module_desc = c_module.get('description')
                        if module_desc:
                             f.write(f"{module_desc}\n\n")

                        for c_step in c_module.get('steps', []):
                            for c_activity in c_step.get('activities', []):
                                act_title = c_activity.get('title')
                                act_type = c_activity.get('type')
                                act_desc = c_activity.get('description')

                                icon = ""
                                if act_type == 'video': icon = "🎥 "
                                elif act_type == 'lab': icon = "LAB: "
                                elif act_type == 'quiz': icon = "❓ "

                                f.write(f"- {icon}**{act_title}** ({act_type})\n")
                                if act_desc:
                                    f.write(f"  - {act_desc}\n")
                        f.write("\n")

                    f.write("---\n\n")
                    time.sleep(1) # Be polite

    print(f"Done. Syllabus saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
