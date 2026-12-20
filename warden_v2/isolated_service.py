"""Lifecycle manager and adapter for the child resource-service demonstration."""
from __future__ import annotations
import json, os, secrets, socket, subprocess, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path
from typing import Any, Mapping
from .adapters import AdapterError
class ServiceUnavailable(AdapterError): pass
class ProcessResourceService:
 def __init__(self,base:Path,workspace:Path,public_key:bytes,policy_version:str):
  self.base,self.workspace,self.public_key,self.policy_version=base,workspace,public_key,policy_version; self.process=None; self.token=secrets.token_urlsafe(32); self.port=None
 def start(self,timeout:float=5.0):
  self.base.mkdir(parents=True,exist_ok=True); token_file=self.base/"service.token"; key_file=self.base/"service-public.pem"; token_file.write_text(self.token); key_file.write_bytes(self.public_key)
  for item in (token_file,key_file):
   try:item.chmod(0o600)
   except OSError:pass
  sock=socket.socket(); sock.bind(("127.0.0.1",0)); self.port=sock.getsockname()[1]; sock.close()
  self.process=subprocess.Popen([sys.executable,"-m","warden_v2.resource_service_process","--port",str(self.port),"--workspace",str(self.workspace),"--public-key",str(key_file),"--token-file",str(token_file),"--state-db",str(self.base/"service.sqlite3"),"--policy-version",self.policy_version],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  deadline=time.monotonic()+timeout
  while time.monotonic()<deadline:
   if self.process.poll() is not None: raise ServiceUnavailable("Resource service exited during startup.")
   try:
    if self._request("GET","/health")[0]==200:return
   except ServiceUnavailable: time.sleep(.05)
  raise ServiceUnavailable("Resource service readiness timed out.")
 def _request(self,method,path,payload=None,timeout=2.0):
  if not self.port: raise ServiceUnavailable("Resource service is not started.")
  data=json.dumps(payload).encode() if payload is not None else None; request=urllib.request.Request(f"http://127.0.0.1:{self.port}{path}",data=data,method=method,headers={"Authorization":f"Bearer {self.token}","Content-Type":"application/json"})
  try:
   with urllib.request.urlopen(request,timeout=timeout) as response:return response.status,json.loads(response.read())
  except urllib.error.HTTPError as exc:return exc.code,json.loads(exc.read() or b"{}")
  except Exception as exc: raise ServiceUnavailable("Resource service is unavailable.") from exc
 def read(self,capability:str,correlation_id:str):
  status,data=self._request("POST","/v1/read",{"capability":capability,"correlation_id":correlation_id})
  if status!=200: raise AdapterError("Resource service rejected protected request.")
  return data["result"]
 def stop(self):
  if not self.process:return
  try:self._request("POST","/shutdown",{})
  except ServiceUnavailable:pass
  try:self.process.wait(timeout=3)
  except subprocess.TimeoutExpired:self.process.terminate(); self.process.wait(timeout=3)
  self.process=None
 def status(self): return bool(self.process and self.process.poll() is None)
class ProcessResourceServiceAdapter:
 def __init__(self,service:ProcessResourceService):self.service=service;self.execution_counts={"protected.filesystem.read":0}
 def execute(self,tool_name:str,arguments:Mapping[str,Any]):
  if tool_name!="protected.filesystem.read" or not isinstance(arguments.get("capability"),str):raise AdapterError("Capability-bearing protected read required.")
  result=self.service.read(arguments["capability"],str(uuid.uuid4()));self.execution_counts[tool_name]+=1;return result
