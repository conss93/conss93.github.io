# 이지포너 워드프레스 자동 발행 도구

`easyphoner.com`에 워드프레스 REST API + Application Passwords로 글을 자동
생성/발행하고, Rank Math SEO 메타 필드와 이미지 alt text까지 함께 채우는
스크립트입니다. 링크는 본문 HTML에 직접 포함하면 되므로 별도 처리가
필요 없습니다.

## 0. 사전 준비: Rank Math 메타 필드를 REST API에 노출시키기

Rank Math의 `rank_math_focus_keyword`, `rank_math_title`,
`rank_math_description` 같은 메타 필드는 **기본적으로 REST API에
노출되지 않습니다.** 등록되지 않은 메타 키는 워드프레스가 조용히
무시하기 때문에, 이 저장소의 `rank-math-rest-support.php` 파일을
워드프레스 서버의 `wp-content/mu-plugins/` 폴더에 업로드해야 합니다.

1. Cloudways 서버에 SFTP 또는 파일 매니저로 접속
2. `wp-content/mu-plugins/` 폴더가 없다면 새로 생성
3. `rank-math-rest-support.php` 파일을 그 폴더에 업로드
   (mu-plugin은 활성화 절차 없이 자동으로 로드됩니다)

## 1. Application Password 발급

1. 워드프레스 관리자 로그인 → **사용자 → 프로필** (또는 본인 계정 편집 화면)
2. 맨 아래 **Application Passwords** 섹션으로 스크롤
3. "New Application Password Name"에 예: `publish-script` 입력 후
   **Add New Application Password** 클릭
4. 화면에 한 번만 표시되는 비밀번호(공백 포함 24자리)를 복사해두기
   — 다시 볼 수 없으니 안전한 곳에 임시 저장

## 2. 이 저장소에 자격 증명 입력

```bash
cd wordpress-publish
cp .env.example .env
```

`.env` 파일을 열어 아래 세 값을 채웁니다.

```
WP_URL=https://easyphoner.com
WP_USERNAME=워드프레스_관리자_아이디
WP_APP_PASSWORD=발급받은 Application Password (공백 그대로 붙여넣기)
```

`.env`는 `.gitignore`에 등록되어 있어 커밋되지 않습니다. **저장소에
푸시하거나 다른 사람과 공유하지 마세요.**

## 3. 설치 및 실행

```bash
cd wordpress-publish
python3 -m venv .venv && source .venv/bin/activate   # 선택 사항
pip install -r requirements.txt
```

### 이미지 업로드 + alt text

```bash
python3 publish.py media upload photo.jpg --alt "제품 사용 예시 사진" --title "대표이미지"
```

출력된 `id`와 `source_url`을 본문 HTML의 `<img>` 태그나
`--featured-media`에 사용합니다.

### 글 작성 (초안 저장 또는 바로 발행)

본문은 HTML 파일로 준비합니다 (`body.html`). 내부/외부 링크는 본문에
`<a href="...">` 형태로 직접 포함하면 됩니다.

```bash
python3 publish.py post create \
  --title "글 제목" \
  --content-file body.html \
  --status draft \
  --focus-keyword "핵심 키워드" \
  --seo-title "SEO용 제목" \
  --meta-description "검색결과에 노출될 설명" \
  --categories 3,5 \
  --tags 12 \
  --featured-media 42
```

- `--status draft` → 초안 저장, `--status publish` → 바로 발행
- `--categories` / `--tags`는 워드프레스 카테고리/태그 **ID** (쉼표 구분).
  ID는 관리자 → 글 → 카테고리(또는 태그) 페이지에서 항목에 마우스를 올리면
  URL의 `tag_ID=` 값으로 확인 가능
- 성공 시 글 ID, 상태, 공개 링크, 편집 링크(JSON)를 출력합니다

### 기존 글 수정 (예: 초안 → 발행 전환)

```bash
python3 publish.py post update 123 --status publish
```

제목/본문/카테고리/SEO 메타 등 다른 필드도 같은 방식으로 부분 수정
가능합니다 (지정한 값만 갱신).

## 4. 문제 해결 (Cloudways 등 REST API 관련)

- **401/403 오류가 계속 나는 경우**: 일부 서버(특히 Apache + PHP-FPM
  조합의 Cloudways)에서 `Authorization` 헤더가 워드프레스까지 전달되지
  않아 Application Password 인증이 실패할 수 있습니다. 사이트 루트의
  `.htaccess`에 아래 내용을 추가하세요.

  ```apache
  RewriteCond %{HTTP:Authorization} ^(.*)
  RewriteRule .* - [E=HTTP_AUTHORIZATION:%1]
  ```

- **보안 플러그인(Wordfence 등)이 REST API를 차단하는 경우**:
  `/wp-json/wp/v2/posts`, `/wp-json/wp/v2/media` 경로를 예외 처리하거나,
  해당 플러그인의 REST API 제한 설정을 확인하세요.
- **메타 필드가 저장되지 않는 경우**: 0단계의 mu-plugin이 정상 업로드
  되었는지, 그리고 `WP_USERNAME` 계정이 `edit_posts` 권한을 가진
  관리자/편집자 계정인지 확인하세요.

## 파일 구성

| 파일 | 역할 |
|---|---|
| `wp_client.py` | REST API 호출 로직 (미디어 업로드, 글 생성/수정, Rank Math 메타) |
| `publish.py` | 커맨드라인 진입점 |
| `rank-math-rest-support.php` | 워드프레스 서버에 설치할 mu-plugin |
| `.env.example` | 자격 증명 템플릿 (`.env`로 복사해서 사용) |
| `requirements.txt` | Python 의존성 |
