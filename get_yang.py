import os
import xml.etree.ElementTree as ET
from ncclient import manager

DEVICE = {
    "host": #SWITCH_IP_ADDRESS#,
    "port": 830,
    "username": #NETCONF_USERNAME#,
    "password": #NETCONF_PASSWORD#,
    "hostkey_verify": False,
    "device_params": {"name": "default"},
}

FILTER = """
<filter xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <netconf-state xmlns="urn:ietf:params:xml:ns:yang:ietf-netconf-monitoring">
    <schemas/>
  </netconf-state>
</filter>
"""

OUTPUT_DIR = "./yang_models"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def download_all_schemas():
    m = manager.connect(**DEVICE)
    try:
        reply = m.get(FILTER)
        root = ET.fromstring(reply.xml)
        ns = {"ncm": "urn:ietf:params:xml:ns:yang:ietf-netconf-monitoring"}

        # 1. Collect unique (identifier, version) pairs to avoid duplicates
        unique_schemas = set()
        for schema in root.findall(".//ncm:schema", ns):
            ident = schema.findtext("ncm:identifier", default="", namespaces=ns)
            ver = schema.findtext("ncm:version", default="", namespaces=ns)
            fmt = schema.findtext("ncm:format", default="", namespaces=ns)

            # Only target the YANG format (skip the duplicate YIN entry)
            if "yang" in fmt.lower() or not fmt:
                unique_schemas.add((ident, ver))

        print(f"Found {len(unique_schemas)} unique YANG schemas to download.\n")

        # 2. Download each schema using its exact identifier and version
        for ident, ver in sorted(unique_schemas):
            filename = f"{ident}@{ver}.yang"
            filepath = os.path.join(OUTPUT_DIR, filename)

            print(f"Downloading {filename}...", end=" ", flush=True)
            try:
                # Explicitly pass both identifier and version
                schema_reply = m.get_schema(identifier=ident, version=ver)

                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(schema_reply.data)
                print("OK")

            except Exception as e:
                print(f"FAILED ({type(e).__name__}: {e})")
                # Reconnect if the switch drops the session on a specific module
                if not m.connected:
                    print("Reconnecting to switch...")
                    m = manager.connect(**DEVICE)

    finally:
        if m and m.connected:
            m.close_session()


if __name__ == "__main__":
    download_all_schemas()
