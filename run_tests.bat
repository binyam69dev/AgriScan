@echo off
cd D:\PROJECTS\AgriScan\ai-service\training
D:\PROJECTS\AgriScan\ai-service\training-venv\Scripts\python.exe -m pytest training/tests/ -v --tb=short