# Study Note

출퇴근길에 가볍게 읽으면서 백엔드 면접을 준비하는 학습 노트다.

- 사이트: <https://Insoo-Hwang.github.io/Study-Note/>
- 목차: [docs/index.md](docs/index.md)

노트 한 편은 질문 하나를 다룬다. 짧은 답과 그림 2개를 먼저 보고, 조건을 바꾼 꼬리 질문 2개에 답한다.

## 구성

| 위치 | 내용 |
|---|---|
| `docs/notes` | CS 핵심 노트 20편 |
| `docs/cases` | 기업의 공개 자료와 이어지는 연습 8편 |
| `_review/이관표.md` | 삭제한 이전 노트 70편과 새 노트를 연결한 기록 |

## 로컬에서 확인

```bash
pip install -r requirements.txt
python -m mkdocs serve -a 127.0.0.1:8765   # 미리보기
python -m mkdocs build --strict            # 링크와 메뉴 검사
```

main 브랜치에 푸시하면 GitHub Actions가 사이트를 배포한다.
