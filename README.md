# Video Archive

`rclone`의 `chunker + union`으로 구글 드라이브 여러 계정에 분산 저장된 대용량 영상을 **중계 서버 없이 브라우저에서 직접 이어 붙여 원본 파일로 다운로드**하게 해주는 정적 웹페이지입니다.

## 동작 방식
- `manifest.json`에 각 영상의 조각 번호·크기·Google Drive `file_id` 목록만 저장합니다.
- 접속자가 **[다운로드]**를 누르면 브라우저의 `File System Access API` (`showSaveFilePicker`)가 디스크에 파일을 먼저 열고, 구글 드라이브에서 조각을 순서대로 받아 **메모리 낭비 없이 즉시 병합 저장**합니다.
- 지원 권장 브라우저: PC **Chrome, Edge, Whale, Brave**

## 사용 방법

### 1. Google Drive API 키 발급 (보안 필수)
1. Google Cloud Console에서 새 프로젝트를 만들고 **Google Drive API**를 활성화합니다.
2. **사용자 인증 정보 → API 키 만들기**를 누릅니다.
3. 생성한 API 키 설정에서:
   - **애플리케이션 제한사항**: `웹사이트` 선택 후 본인 GitHub Pages 주소 추가 (예: `https://<아이디>.github.io/video-archive/*`)
   - **API 제한사항**: `키 제한` → **Google Drive API**만 선택

### 2. 구글 드라이브 폴더 공개
- 6개 구글 드라이브에서 영상 조각들이 들어 있는 폴더를 각각 **링크가 있는 모든 사용자 - 뷰어(읽기 전용)**로 설정합니다.

### 3. `manifest.json` 생성 및 업로드
로컬 PC(`rclone` 설치됨)에서 아래 명령을 실행하세요.

```bash
python3 build_manifest.py \
  --api-key "발급받은_API_키" \
  --title "내 영상 아카이브" \
  gdrive1:폴더 gdrive2:폴더 gdrive3:폴더 gdrive4:폴더 gdrive5:폴더 gdrive6:폴더
```

생성된 `manifest.json`을 이 저장소에 덮어쓰기(커밋)하면 GitHub Pages에 바로 반영됩니다.

## 주의 사항
- `rclone`의 OAuth 토큰(`rclone.conf`)은 **절대** 이 저장소에 올리지 마세요.
- 공개 공유 시 특정 조각 파일에 다운로드가 몰리면 구글 드라이브 자체의 **24시간 다운로드 초과(403)** 제한이 걸릴 수 있습니다.
