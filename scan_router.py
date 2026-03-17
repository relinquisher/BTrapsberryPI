import yaml, hashlib, requests, re

with open("/home/pi/homecoming-detector/config.yaml") as f:
    config = yaml.safe_load(f)

r = config["router"]
realm = "WRC-BE72XSD"
md5hash = hashlib.md5((r["username"] + ":" + realm + ":" + r["password"]).encode()).hexdigest()

s = requests.Session()
s.post("http://192.168.2.1/cgi-bin/luci/auth", data={"username": r["username"], "password": "", "hash": md5hash})

# Get fixed-dhcp page which had MAC/IP pairs
resp = s.get("http://192.168.2.1/cgi-bin/luci/menu/fixed-dhcp")

# Extract the JS data variables
for var_name in ["dataStr", "dataIpaddr", "dataMAC", "dataComment"]:
    match = re.search(r'var\s+' + var_name + r'\s*=\s*"([^"]*)"', resp.text)
    if match:
        print(f"{var_name} = \"{match.group(1)}\"")

# Also print all var definitions that have data
print("\n=== All vars ===")
for match in re.findall(r'var\s+(\w+)\s*=\s*"([^"]*)"', resp.text):
    if match[1]:  # non-empty value
        print(f"  {match[0]} = \"{match[1]}\"")

# Also try the LAN settings page with apply=listjumpfixedip
resp2 = s.get("http://192.168.2.1/cgi-bin/luci/menu/lan-settings?apply=listjumpfixedip")
print(f"\nlan-settings?listjumpfixedip: {resp2.status_code} len={len(resp2.text)}")
# Check for MAC/IP data
macs = re.findall(r'[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}', resp2.text)
ips = re.findall(r'192\.168\.2\.\d+', resp2.text)
print(f"MACs: {macs}")
print(f"IPs: {ips}")
