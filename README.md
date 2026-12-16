# 비전검사 PoC 웹앱

규칙 기반 이미지 분석으로 ROI, 측정값, OK/NG와 PoC 점수를 보여주는 로컬 Streamlit 앱입니다. 이 앱은 제조 품질 보증용이 아니며 현재 기본 규칙은 실제 현장 샘플로 검증되지 않았습니다.

## 실행 환경

- Windows 11
- Python 3.13 권장
- VS Code와 Python 확장

## 처음 실행하기

VS Code에서 이 프로젝트 폴더를 열고 **터미널 → 새 터미널**을 선택합니다. 터미널이 PowerShell인지 확인한 뒤 프로젝트 루트에서 아래 명령을 한 단계씩 실행합니다.

1. `.venv` 가상환경이 없다면 만듭니다.

   ```powershell
   py -3.13 -m venv .venv
   ```

2. 의존성을 설치합니다. 프로젝트 가상환경의 Python을 직접 지정하므로 시스템 Python에는 설치되지 않습니다.

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. VS Code에서 `Ctrl+Shift+P`를 누르고 **Python: Select Interpreter**를 선택한 다음 `.venv\Scripts\python.exe`를 선택합니다. 이 저장소는 프로젝트 기본 인터프리터도 `.venv`로 설정합니다.

4. 앱을 실행합니다.

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

   Streamlit은 로컬 브라우저에서 앱을 엽니다. 터미널에 표시되는 로컬 주소를 사용하세요. 다른 컴퓨터에서 접속할 수 있도록 네트워크 주소를 바인딩하지 않습니다.

## 테스트 실행

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

테스트 이미지는 메모리에서 합성하므로 현장 이미지나 개인/기밀 이미지를 저장소에 추가하지 않습니다.

## 입력 및 판정 제한

- PNG, JPG, JPEG 이미지 한 장
- 최대 파일 크기 10 MB, 최대 해상도 25 MP
- 기본 ROI는 이미지 전체이며, 사각 ROI를 백분율로 조정할 수 있습니다.
- 규칙은 ROI의 회색조 밝기가 30~220 범위 밖인 픽셀 비율을 계산합니다.
- 기본 허용 비율은 5%이며, 초과하면 NG로 표시합니다.
- 점수는 `100 × (1 - 후보 픽셀 비율)`이며 확률/신뢰도가 아닙니다.
- 기본값은 시연용입니다. 승인된 현장 샘플과 기준으로 검증하기 전에는 생산 판정에 사용하지 마세요.
- 이미지와 결과는 앱 세션에서만 처리되며 영구 저장하거나 외부로 전송하지 않습니다.
