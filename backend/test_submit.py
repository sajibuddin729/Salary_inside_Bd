import requests
import re

session = requests.Session()
r = session.get('http://127.0.0.1:3001/submit/')
csrf_match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text)

if csrf_match:
    csrf_token = csrf_match.group(1)
    data = {
        'csrfmiddlewaretoken': csrf_token,
        'company_name': 'Test Corp Python',
        'job_title': 'Dev Ops',
        'experience_level': '3-5',
        'location': 'dhaka',
        'salary_monthly': '80000',
        'consent': 'on'
    }
    r2 = session.post('http://127.0.0.1:3001/submit/', data=data, headers={'Referer': 'http://127.0.0.1:3001/submit/'})
    print(f"Status Code: {r2.status_code}")
    if r2.status_code == 200:
        print("Success!")
    else:
        print("Failed. Output:")
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(r2.text, 'html.parser')
        err = soup.find(id='traceback_area')
        if err:
            print(err.text[:500])
        else:
            print(r2.text[:500])
else:
    print("No CSRF token found in the form.")
