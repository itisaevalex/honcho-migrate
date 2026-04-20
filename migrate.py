import requests
import json
import argparse
import sys

def api_v3(url, token, method="POST", body=None):
    headers = {"Content-Type": "application/json"}
    if token: headers["Authorization"] = f"Bearer {token}"
    try:
        r = requests.request(method, url, json=body or {}, headers=headers, timeout=60)
        return r.json() if r.ok else {"error": r.text, "status": r.status_code}
    except Exception as e:
        return {"error": str(e)}

def migrate(source_url, source_key, target_url, target_key):
    print(f"🚀 V3 Migration: {source_url} -> {target_url}")
    ws_data = api_v3(f"{source_url}/workspaces", source_key, method="POST", body={"size": 100})
    workspaces = ws_data.get("items", []) if isinstance(ws_data, dict) else []
    for ws in workspaces:
        ws_id = ws["id"]
        print(f"\n📁 Workspace: {ws_id}")
        api_v3(f"{target_url}/workspaces", target_key, method="POST", body={"id": ws_id})
        peers_data = api_v3(f"{source_url}/workspaces/{ws_id}/peers", source_key, method="POST", body={"size": 100})
        peers = peers_data.get("items", []) if isinstance(peers_data, dict) else []
        for peer in peers:
            p_id = peer["id"]
            print(f"   👤 Peer: {p_id}")
            api_v3(f"{target_url}/workspaces/{ws_id}/peers", target_key, method="POST", body={"id": p_id})
            conc_data = api_v3(f"{source_url}/peers/{p_id}/conclusions", source_key, method="POST", body={"size": 100})
            if "items" in conc_data:
                for c in conc_data["items"]:
                    api_v3(f"{target_url}/peers/{p_id}/conclusions", target_key, method="POST", body={"content": c["content"]})
                print(f"      ✅ {len(conc_data['items'])} Conclusions migrated")
            sess_data = api_v3(f"{source_url}/workspaces/{ws_id}/sessions", source_key, method="POST", body={"size": 100})
            sessions = sess_data.get("items", []) if isinstance(sess_data, dict) else []
            for sess in sessions:
                s_id = sess["id"]
                api_v3(f"{target_url}/workspaces/{ws_id}/sessions", target_key, method="POST", body={"id": s_id})
                msg_data = api_v3(f"{source_url}/sessions/{s_id}/messages", source_key, method="POST", body={"size": 100})
                if "items" in msg_data:
                    api_v3(f"{target_url}/sessions/{s_id}/messages/batch", target_key, method="POST", body={"messages": msg_data["items"]})
                    print(f"      ✉️  {len(msg_data['items'])} messages migrated")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate Honcho V3 data")
    parser.add_argument("--source", default="https://api.honcho.dev/v3")
    parser.add_argument("--source-key", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--target-key", default="")
    args = parser.parse_args()
    migrate(args.source, args.source_key, args.target, args.target_key)
