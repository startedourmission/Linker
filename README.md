# Python SNS Automation Toolkit

자동화된 SNS 콘텐츠 수집 및 포스팅 도구입니다.

## 주요 기능

- 멀티 플랫폼 콘텐츠 수집 (X/Twitter, Threads, LinkedIn, Facebook)
- 키워드, 기간, 계정 기반 검색
- 자동 포스팅 및 예약 기능
- 안전한 API 키 관리
- SQLite 기반 데이터 관리

## 설치

```bash
# 저장소 클론
git clone <repository-url>
cd Linker

# 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt
```

## 설정

1. `config.json` 파일 생성:

```json
{
  "x_twitter": {
    "api_key": "YOUR_API_KEY",
    "api_secret": "YOUR_API_SECRET",
    "access_token": "YOUR_ACCESS_TOKEN",
    "access_token_secret": "YOUR_ACCESS_TOKEN_SECRET",
    "bearer_token": "YOUR_BEARER_TOKEN"
  },
  "threads": {
    "username": "YOUR_USERNAME",
    "password": "YOUR_PASSWORD"
  },
  "linkedin": {
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "access_token": "YOUR_ACCESS_TOKEN"
  },
  "facebook": {
    "access_token": "YOUR_ACCESS_TOKEN",
    "page_id": "YOUR_PAGE_ID"
  }
}
```

2. `.gitignore`에 `config.json`이 포함되어 있는지 확인하세요 (이미 포함되어 있습니다).

## 사용법

### 콘텐츠 수집

```bash
# X(Twitter)에서 키워드로 검색
python main.py scrape --platform x --keyword "Python" --count 10

# 기간 지정 검색
python main.py scrape --platform x --keyword "AI" --days 7

# 특정 계정의 포스트 수집
python main.py scrape --platform x --account "@username" --count 20
```

### 포스팅

```bash
# 수집된 콘텐츠 즉시 포스팅
python main.py post --platform x

# 예약 포스팅
python main.py schedule --platform x --datetime "2024-01-01 12:00"
```

### 데이터베이스 관리

```bash
# 저장된 포스트 확인
python main.py list

# 포스트 삭제
python main.py delete --id <post_id>
```

## 프로젝트 구조

```
Linker/
├── config/
│   └── config_manager.py      # API 키 관리
├── scrapers/
│   ├── base_scraper.py        # 기본 스크래퍼 클래스
│   ├── x_scraper.py           # X(Twitter) 스크래퍼
│   ├── threads_scraper.py     # Threads 스크래퍼
│   ├── linkedin_scraper.py    # LinkedIn 스크래퍼
│   └── facebook_scraper.py    # Facebook 스크래퍼
├── storage/
│   └── db_manager.py          # SQLite 데이터베이스 관리
├── posting/
│   ├── post_engine.py         # 포스팅 엔진
│   └── scheduler.py           # 예약 기능
├── utils/
│   ├── logger.py              # 로깅 유틸리티
│   └── validators.py          # 입력 검증
├── main.py                    # CLI 진입점
├── requirements.txt
├── .gitignore
└── README.md
```

## 보안 주의사항

- `config.json` 파일을 절대 버전 관리 시스템에 커밋하지 마세요
- API 키와 토큰을 코드에 하드코딩하지 마세요
- 프로덕션 환경에서는 환경 변수 사용을 권장합니다

## API Rate Limit 준수

각 플랫폼의 API 사용 제한을 준수하기 위해 자동 지연 기능이 구현되어 있습니다.

## 라이센스

MIT License

## 기여

이슈 및 풀 리퀘스트를 환영합니다!
