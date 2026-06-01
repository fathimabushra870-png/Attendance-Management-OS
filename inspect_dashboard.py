import urllib.request
import urllib.parse
import http.cookiejar

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
data = urllib.parse.urlencode({'username': 'admin', 'password': 'admin123'}).encode()
opener.open('http://127.0.0.1:5000/login', data=data)
html = opener.open('http://127.0.0.1:5000/dashboard').read().decode('utf-8')
start = html.index('<div class="hero-buttons">')
end = html.index('</div>', start)
print(html[start:end+6])
