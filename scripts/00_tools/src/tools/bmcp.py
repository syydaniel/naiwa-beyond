#!/usr/bin/env python3
"""Tiny client for the blender-mcp addon socket (same protocol the MCP server uses).

usage:
  bmcp.py exec  <file.py>          run a python file inside Blender
  bmcp.py code  "<python code>"    run inline code
  bmcp.py cmd   <type> [json]      send a raw command (e.g. get_scene_info)
"""
import json, socket, sys


def send(cmd, timeout=1800):
    s = socket.create_connection(("localhost", 9876), timeout=timeout)
    s.sendall(json.dumps(cmd).encode())
    buf = b""
    while True:
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
        try:
            res = json.loads(buf.decode())
            break
        except json.JSONDecodeError:
            continue
    s.close()
    return res


def main():
    mode = sys.argv[1]
    if mode in ("exec", "code"):
        code = open(sys.argv[2]).read() if mode == "exec" else sys.argv[2]
        res = send({"type": "execute_code", "params": {"code": code}})
        if res.get("status") == "success":
            out = res["result"].get("result", "")
            print(out if out else "(ok)")
        else:
            msg = res.get("message", res)
            try:
                d = json.loads(msg)
                print("ERROR:", d.get("exception_type"), d.get("message"))
                print(d.get("traceback", ""))
            except Exception:
                print("ERROR:", msg)
            sys.exit(1)
    else:
        params = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        print(json.dumps(send({"type": sys.argv[2], "params": params}), indent=1)[:20000])


if __name__ == "__main__":
    main()
