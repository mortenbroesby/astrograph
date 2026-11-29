"""Exercise both adapters against a pinned, real release on a disposable public fixture."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import proxy
import study_capture as study


def verify(binary):
    if study.prior.sha(binary.read_bytes())!=study.prior.BINARY:
        raise ValueError("wrong executable")
    with tempfile.TemporaryDirectory() as temp:
        scratch=Path(temp)
        source=scratch/"source";source.mkdir()
        (source/"sample.ts").write_text("export function sampleSymbol() {}\n")
        base=[str(binary),"serve","--root",str(source)]
        requests=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                  "capabilities":{},"clientInfo":{"name":"probe","version":"1"}}},
                  {"jsonrpc":"2.0","method":"notifications/initialized"},
                  {"jsonrpc":"2.0","id":2,"method":"tools/list"},
                  {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"search_code","arguments":{
                       "query":"sampleSymbol","mode":"lexical","limit":2}}}]
        wire=b"".join(json.dumps(q).encode()+b"\n" for q in requests)
        def response(argv):
            received=subprocess.run(argv,input=wire,capture_output=True,check=True,timeout=15)
            return [json.loads(line) for line in received.stdout.splitlines()]
        original=response(base)
        if len(original)!=3 or "sampleSymbol" not in json.dumps(original[-1].get("result")):
            raise ValueError("release did not retrieve fixture")
        result={}
        for arm in ("control","candidate"):
            receipt=scratch/(arm+"-inventory")
            rows=response([sys.executable,str(study.HERE/"proxy.py"),arm,str(receipt),*base])
            tools=rows[1]["result"]["tools"]
            if arm=="candidate":
                target,=[tool for tool in tools if tool["name"]=="search_code"]
                if target["inputSchema"]["properties"]["limit"].pop("description")!=proxy.DESCRIPTION:
                    raise ValueError("wrong intervention")
            if rows!=original:
                raise ValueError("adapter changed another field or response")
            result[arm]=json.loads(receipt.read_bytes())
        return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("binary",type=Path)
    print(json.dumps(verify(parser.parse_args().binary.resolve()),indent=2))
