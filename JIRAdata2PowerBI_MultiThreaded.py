import os
from jira import JIRA
import pandas as pd
from concurrent.futures import ThreadPoolExecutor

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time 
from cryptography.fernet import Fernet
import json, datetime
import shutil

YOUR_JIRA_URL = os.getenv("JIRA_URL", "https://central.jira.automotive.cloud")
YOUR_EMAIL = os.getenv("JIRA_EMAIL", "uia90906")
YOUR_API_TOKEN = os.getenv("JIRA_API_TOKEN", "Nzk3ODI2NDEwOTU3OpQTWna9jdnfjHyorW2M7AxovI22")

QUERY = (
    "assignee in (uidq7228,uif39846,uif20702,uic46140,uie72946,UIE54990,uif56987,uie98241,"
    "uib24784,uie48505,uig15917,uif08872,uie78534,uie64526,uif14016,uig34398,UIE70173,"
    "uif61840,uif46262,uif65096,UIF03087,uif04997,uic18301,uig34885,uie96611,uie81517,"
    "uie82442,uif27217,uif51956,uif72371,uif52233) and createdDate > 2024-06-01 and status not in (Canceled,Cancelled)"
)

FIELDS = [
    'Key', 'FixVersion', 'Summary', 'Assignee', 'Created', 'Status', 'Labels', 'ScrumTeam', 'Sprint',
    'Updated', 'Priority', 'IssueType', 'ProjectKey', 'ProjectName', 'StoryPoints', 'DateUpdated'
]

def extract_sprint_name(issue):
    for attr_name, attr_value in issue.fields.__dict__.items():
        if attr_name and 'sprint' in attr_name.lower() and attr_value:
            try:
                sprint_str = attr_value[0]
                loc1 = sprint_str.find('name=') + 5
                loc2 = sprint_str[loc1:].find(',')
                return sprint_str[loc1:loc1+loc2] if loc1 > 4 and loc2 > -1 else ""
            except Exception:
                continue
    return ""

def extract_story_points(issue):
    fields = issue.fields
    if hasattr(fields, 'customfield_10002') and fields.customfield_10002 is not None:
        return fields.customfield_10002
    if hasattr(fields, 'timeoriginalestimate') and fields.timeoriginalestimate is not None:
        return fields.timeoriginalestimate / (3600 * 8)
    return ""

def fetch_issues(jira_conn, query, batch_size=999):  # Increase batch size for fewer API calls
    start_at = 0
    total = 1
    all_issues = []
    while start_at < total:
        issues = jira_conn.search_issues(query, startAt=start_at, maxResults=batch_size)
        if start_at == 0:
            total = issues.total
            print(f"Total records to fetch: {total}")
        all_issues.extend(issues)
        print(f"Fetched {len(issues)} issues (up to {start_at + len(issues)})")
        start_at += len(issues)
        if not issues:
            break
    return all_issues

def issue_to_row(issue):
    fields = issue.fields
    return {
        'Key': getattr(issue, 'key', ''),
        'FixVersion': ', '.join([fv.name for fv in getattr(fields, 'fixVersions', [])]) or '',
        'Summary': getattr(fields, 'summary', ''),
        'Assignee': getattr(getattr(fields, 'assignee', None), 'displayName', ''),
        'Created': getattr(fields, 'created', ''),
        'Status': getattr(getattr(fields, 'status', None), 'name', ''),
        'Labels': ', '.join(getattr(fields, 'labels', [])) or '',
        # 'ScrumTeam': ', '.join([s.name for s in issue.fields.customfield_10008]) if issue.fields.customfield_10008 else None
        'Sprint': extract_sprint_name(issue),
        'Updated': getattr(fields, 'updated', ''),
        'Priority': getattr(getattr(fields, 'priority', None), 'name', ''),
        'IssueType': getattr(getattr(fields, 'issuetype', None), 'name', ''),
        'ProjectKey': getattr(getattr(fields, 'project', None), 'key', ''),
        'ProjectName': getattr(getattr(fields, 'project', None), 'name', ''),
        'StoryPoints': extract_story_points(issue),
        'DateUpdated': str(datetime.date.today())
    }
    
def ccbooking(from_date, to_date):
    # Generate a key (save this securely!)
    with open("d:\secret.key", "rb") as key_file:
        key = key_file.read()
    cipher = Fernet(key)

    # decrypt and load
    with open(r"d:\encrypted_creds.bin", "rb") as f:
        encrypted_data = f.read()
    decrypted = json.loads(cipher.decrypt(encrypted_data).decode())

    # Extract credentials
    usr = decrypted["username"]
    pwd = decrypted["password"]
    reports = ["https://ewps.conti.de:8443/booking/reports/cost_center_monthly_report/",
               "https://ewps.conti.de:8443/booking/reports/supervisor/",
               "https://hrms-india.cw01.contiwan.com/CAM/Attendance2/RptDailyAttendanceNew?id=MonthlyMuster"]
    for idx, report in enumerate(reports):
        
        if idx == 0:
            driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
            driver.get(report)
            wait = WebDriverWait(driver, 5)
            userName = wait.until(EC.presence_of_element_located((By.ID, "id_login")))
            userName.send_keys(usr)
            wait = WebDriverWait(driver, 5)
            password = wait.until(EC.presence_of_element_located((By.ID, "id_password")))
            password.send_keys(pwd)
            password.send_keys(Keys.RETURN)
            wait = WebDriverWait(driver, 25)
            button = wait.until(EC.presence_of_element_located((By.ID, "exportReport")))
            button.click()
            time.sleep(15)
        elif idx == 1:
            driver.get(report)
            button = wait.until(EC.presence_of_element_located((By.ID, "exportReport")))
            button.click()
            time.sleep(15)
        # Wait up to 20 seconds for the button to be present
        elif idx == 2:
            driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
            driver.get(report)
            wait = WebDriverWait(driver, 5)
            userName = wait.until(EC.presence_of_element_located((By.ID, "txt_Username")))
            userName.send_keys(usr)
            wait = WebDriverWait(driver, 5)
            password = wait.until(EC.presence_of_element_located((By.ID, "txt_Password")))
            password.send_keys(pwd)
            password.send_keys(Keys.RETURN)
            wait = WebDriverWait(driver, 25)
            time.sleep(5)
            driver.get(report)
            
            # Locate the date input element
            date_input = driver.find_element(By.ID, "ctl00_cphMainBody_txt_FromDate")  # Use your actual locator
            from_date_format = "arguments[0].value =  '" + from_date + "' ; arguments[0].dispatchEvent(new Event('input'));"
            driver.execute_script(from_date_format, date_input)
            # driver.execute_script("arguments[0].value = '2025-02-20'; arguments[0].dispatchEvent(new Event('input'));", date_input)
            
            date_input = driver.find_element(By.ID, "ctl00_cphMainBody_txt_ToDate")  # Use your actual locator
            to_date_format = "arguments[0].value =  '" + to_date + "' ; arguments[0].dispatchEvent(new Event('input'));"
            driver.execute_script(to_date_format, date_input)
            # driver.execute_script("arguments[0].value = '2025-03-30'; arguments[0].dispatchEvent(new Event('input'));", date_input)

            button = wait.until(EC.presence_of_element_located((By.ID, "ctl00_cphMainBody_lblGetReport2")))
            button.click()
            button = wait.until(EC.presence_of_element_located((By.ID, "ctl00_cphMainBody_ReportViewer1_ctl05_ctl04_ctl00_ButtonLink")))
            button.click()
            time.sleep(5)
            button = wait.until(EC.presence_of_element_located((By.ID,"ctl00_cphMainBody_ReportViewer1_ctl05_ctl04_ctl00_ButtonLink")))
            
            # Select the excel option from the drop down menu
            element = driver.find_element(By.CSS_SELECTOR, "#ctl00_cphMainBody_ReportViewer1_ctl05_ctl04_ctl00_Menu > div:nth-child(2) > a")
            element.click()

    folder = os.path.join(os.path.expanduser("~"), "Downloads")
    ccPrefix = "CostCenterReport" 
    cur_date = time.strftime("%Y-%m-%d") # e.g., "Report_"
    supPrefix = "SupervisorTeamReport"
    monthlyMuster = "RptMonthlyMusterSummaryConti"
    check_reports = [ccPrefix, supPrefix, monthlyMuster]
    # List all files in the folder and find the first with the prefix
    for ind, chkRport in enumerate(check_reports):
        if ind == 0:
            matching_files = [f for f in os.listdir(folder) if f.startswith(chkRport + "_" + cur_date)]
        elif ind == 1:
            matching_files = [f for f in os.listdir(folder) if f.startswith(chkRport + cur_date)]
        elif ind == 2:
            matching_files = [f for f in os.listdir(folder) if f.startswith(chkRport)]
        if matching_files:
            file_path = os.path.join(folder, matching_files[0])
            output_path = os.path.join(os.path.expanduser("~"), "OneDrive - Aumovio SE", "#Reports", f"{chkRport}.xlsx")
            if os.path.exists(output_path):
                time.sleep(2)
                os.remove(output_path)
                print(f"Deleted existing file: {output_path}")
            time.sleep(2)
            shutil.move(file_path, output_path)
            print(f"Found file and copied to destination: {output_path}")
        else:
            print(f"No file found with the given prefix : {chkRport}")

def main():    
    try:
        from_date = time.strftime("%Y-%m-01")  # First day of current month
        to_date = time.strftime("%Y-%m-%d")     # Current date
        ccbooking(from_date, to_date)
        jira_conn = JIRA(YOUR_JIRA_URL, token_auth=YOUR_API_TOKEN)
        print("Successfully connected to Jira!")
    except Exception as e:
        print(f"Connection to Jira failed: {e}")
        return

    try:
        issues = fetch_issues(jira_conn, QUERY, batch_size=999)
        # Use ThreadPoolExecutor for parallel processing of issue objects
        with ThreadPoolExecutor(max_workers=8) as executor:
            data_rows = list(executor.map(issue_to_row, issues))
        df = pd.DataFrame(data_rows, columns=FIELDS)
        output_path = os.path.join(os.path.expanduser("~"), "OneDrive - Aumovio SE", "#Reports", "jira_data.csv")
        df.to_csv(output_path, index=False)
        print(f"Data saved to {output_path}")
        print(df.head())
    except Exception as e:
        print(f"Failed to extract or save Jira data: {e}")

if __name__ == "__main__":
    main()