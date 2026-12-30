# Study Note

Java와 Spring으로 백엔드를 개발하는 데 필요한 CS 개념을 원리부터 정리한 학습 노트다.

- 사이트: <https://Insoo-Hwang.github.io/Study-Note/>
- 목차: [study-cs/README.md](study-cs/README.md)

노트 한 편은 개념 하나를 다룬다. 정의와 작동 순서를 예와 그림으로 설명하고, 실무에서 만나는 문제로 이어진다. 마지막에는 핵심 한 문단과, 면접에서 이어서 나올 만한 질문의 답이 있다.

## 구성

| 위치 | 내용 |
|---|---|
| `study-cs` | 기본 노트 32편과 기업 사례 8편. 사이트에 보이는 문서 |
| `study-cs/_review/이관표.md` | 이전 노트의 내용이 새 문서 어디로 갔는지 적은 기록 |
| `docs`, `_review` | 이전에 만든 짧은 노트 28편과 그 기록 |
| `overrides` | 사이트의 글꼴, 색, 그림 모양, 책갈피 |

## 로컬에서 확인

```bash
pip install -r requirements.txt
python -m mkdocs serve -a 127.0.0.1:8765   # 미리보기
python -m mkdocs build --strict            # 링크와 메뉴 검사
```

main 브랜치에 푸시하면 GitHub Actions가 사이트를 배포한다.
