# PRODUCT.md — TechHub Learning

Product truth for this project. Visual decisions live in `DESIGN.md`; this file does not describe styling.

## Platform

Web. Flask application factory, Jinja templates, server-rendered HTML, MySQL 8. Interface language is Vietnamese (`lang="vi"`).

## What it is

A moderated learning-library and community site for technology students: upload lecture materials (PDF/DOCX/PPTX), browse and search them, save and discuss them, publish Markdown articles, and ask a retrieval-grounded AI study assistant. Built as a Python course project ("Đồ án Python nâng cao") and used as a working demo, not a commercial product.

## Users

- **Thành viên (user)** — students. Browse, search, save, download approved materials, comment, write posts, ask the assistant, upload contributions.
- **Kiểm duyệt viên (moderator)** — reviews the pending queue, approves/rejects/re-hides materials, reads the moderation log.
- **Quản trị viên (admin)** — everything moderators do, plus account roles/status, subjects, categories, and TCP connectivity checks.

Public visitors can read approved materials and published posts; commenting, uploading, saving and the assistant require an account.

## Jobs to be done

1. Find a specific handout for a subject or keyword, fast.
2. Judge whether a file is worth opening before downloading (format, size, subject, description, who shared it).
3. Contribute a file and understand its moderation state.
4. Keep a personal shelf of saved materials.
5. Write and share a written explainer in Markdown.
6. Ask a question and see which library sources the answer came from.
7. As a moderator/admin, clear a queue and keep an auditable trail.

## Content model

- **Resource** — title, description, subject, category, tags, one file (extension, size, original name), owner, status (`pending` / `approved` / `rejected` / `hidden`), rejection reason, download count.
- **Subject** and **Category** — admin-managed taxonomy used for filtering.
- **Post** — Markdown article with subject/category, author, published/draft state, comments.
- **Comment** — on resources and posts; author or moderator can hide.
- **Moderation log** — append-only record of approve/reject/resubmit/delete/hide/restore actions with reasons.
- **AI exchange** — question, answer, mode, cited sources; not persisted server-side.

## Constraints (durable)

- Vietnamese copy throughout, including diacritics in headings and labels.
- Uploaded files live outside `static/` and are served only through an access-checked download route; no public storage URLs.
- Materials are public only after approval. Editing an approved material returns it to `pending`.
- The AI assistant is free-model only (OpenRouter free router or offline demo), sends only the current question plus up to four public retrieved passages, and requires explicit consent for real-model mode. It cites sources as `[1]`, `[2]` and labels answers that fall outside the library.
- Retrieval is BM25, not embeddings. Scanned PDFs are not OCR'd. The assistant is a starting point, not an authority.
- The app is a demo: seeded accounts (`admin_demo`, `moderator_demo`, `student_demo`), local MySQL instance, local file storage.

## Brand

Name: **TechHub Learning**, presented with the line "Learning Collective". Voice is encouraging and plain-spoken, slightly aspirational ("Học cùng nhau. Tiến xa hơn."), never salesy. Existing copy is part of the product and is preserved across visual work.

## Non-goals

- Not a video course platform, not a marketplace, not a social network feed.
- No payments, no public API product, no multi-tenant administration.
