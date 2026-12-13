cd D:\PROJECTS\AgriScan\ai-service
.\training-venv\Scripts\python.exe -m pytest training/tests/test_pilot.py::TestPhase53Pilot::test_model_constructs -v --tb=short
timeout /t /t 1 >nul
cls
.\training-venv\Scripts\python.exe -m pytest training/tests/test_pilot.py::TestPhase53Pilot::test_pilot_runs_without_test_access -v --tb=short
timeout /t /t 1 >nul
cls
.\training-venv\Scripts\python.exe -m pytest training/tests/test_pilot.py::TestPhase53Pilot::test_artifact_format -v --tb=short
timeout /t /t 1 >nul
cls
echo.
echo === SUMMARY ===
echo.