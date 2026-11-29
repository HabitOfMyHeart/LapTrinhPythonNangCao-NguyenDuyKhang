-- Generated from Alembic migration history; MySQL 8, utf8mb4.
CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 20325335a64b

CREATE TABLE categories (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    name VARCHAR(100) NOT NULL, 
    slug VARCHAR(120) NOT NULL, 
    description TEXT NOT NULL, 
    CONSTRAINT pk_categories PRIMARY KEY (id), 
    CONSTRAINT uq_categories_name UNIQUE (name), 
    CONSTRAINT uq_categories_slug UNIQUE (slug)
);

CREATE TABLE roles (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    name VARCHAR(20) NOT NULL, 
    description VARCHAR(200), 
    CONSTRAINT pk_roles PRIMARY KEY (id), 
    CONSTRAINT uq_roles_name UNIQUE (name)
);

CREATE TABLE subjects (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    name VARCHAR(100) NOT NULL, 
    slug VARCHAR(120) NOT NULL, 
    description TEXT NOT NULL, 
    CONSTRAINT pk_subjects PRIMARY KEY (id), 
    CONSTRAINT uq_subjects_name UNIQUE (name), 
    CONSTRAINT uq_subjects_slug UNIQUE (slug)
);

CREATE TABLE tags (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    name VARCHAR(40) NOT NULL, 
    slug VARCHAR(80) NOT NULL, 
    CONSTRAINT pk_tags PRIMARY KEY (id), 
    CONSTRAINT uq_tags_name UNIQUE (name), 
    CONSTRAINT uq_tags_slug UNIQUE (slug)
);

CREATE TABLE users (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    role_id INTEGER NOT NULL, 
    username VARCHAR(40) NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    full_name VARCHAR(100) NOT NULL, 
    bio TEXT NOT NULL, 
    active BOOL NOT NULL, 
    session_version INTEGER NOT NULL, 
    created_at DATETIME NOT NULL, 
    updated_at DATETIME NOT NULL, 
    CONSTRAINT pk_users PRIMARY KEY (id), 
    CONSTRAINT fk_users_role_id_roles FOREIGN KEY(role_id) REFERENCES roles (id), 
    CONSTRAINT uq_users_email UNIQUE (email), 
    CONSTRAINT uq_users_username UNIQUE (username)
);

CREATE TABLE api_tokens (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    user_id INTEGER NOT NULL, 
    token_hash VARCHAR(64) NOT NULL, 
    session_version INTEGER NOT NULL, 
    expires_at DATETIME NOT NULL, 
    revoked_at DATETIME, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_api_tokens PRIMARY KEY (id), 
    CONSTRAINT fk_api_tokens_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_api_tokens_token_hash UNIQUE (token_hash)
);

CREATE TABLE posts (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    author_id INTEGER NOT NULL, 
    subject_id INTEGER NOT NULL, 
    category_id INTEGER NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    slug VARCHAR(240) NOT NULL, 
    body_source TEXT NOT NULL, 
    body_html TEXT NOT NULL, 
    is_published BOOL NOT NULL, 
    created_at DATETIME NOT NULL, 
    updated_at DATETIME NOT NULL, 
    CONSTRAINT pk_posts PRIMARY KEY (id), 
    CONSTRAINT fk_posts_author_id_users FOREIGN KEY(author_id) REFERENCES users (id), 
    CONSTRAINT fk_posts_category_id_categories FOREIGN KEY(category_id) REFERENCES categories (id), 
    CONSTRAINT fk_posts_subject_id_subjects FOREIGN KEY(subject_id) REFERENCES subjects (id), 
    CONSTRAINT uq_posts_slug UNIQUE (slug)
);

CREATE INDEX ix_posts_author_id ON posts (author_id);

CREATE INDEX ix_posts_category_id ON posts (category_id);

CREATE INDEX ix_posts_is_published ON posts (is_published);

CREATE INDEX ix_posts_subject_id ON posts (subject_id);

CREATE TABLE resources (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    owner_id INTEGER NOT NULL, 
    subject_id INTEGER NOT NULL, 
    category_id INTEGER NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    slug VARCHAR(240) NOT NULL, 
    description TEXT NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    rejection_reason VARCHAR(1000) NOT NULL, 
    approved_at DATETIME, 
    approved_by INTEGER, 
    deleted_at DATETIME, 
    created_at DATETIME NOT NULL, 
    updated_at DATETIME NOT NULL, 
    CONSTRAINT pk_resources PRIMARY KEY (id), 
    CONSTRAINT ck_resources_status CHECK (status IN ('pending','approved','rejected','hidden')), 
    CONSTRAINT fk_resources_approved_by_users FOREIGN KEY(approved_by) REFERENCES users (id), 
    CONSTRAINT fk_resources_category_id_categories FOREIGN KEY(category_id) REFERENCES categories (id), 
    CONSTRAINT fk_resources_owner_id_users FOREIGN KEY(owner_id) REFERENCES users (id), 
    CONSTRAINT fk_resources_subject_id_subjects FOREIGN KEY(subject_id) REFERENCES subjects (id), 
    CONSTRAINT uq_resources_slug UNIQUE (slug)
);

CREATE INDEX ix_resource_status_date ON resources (status, created_at);

CREATE INDEX ix_resources_category_id ON resources (category_id);

CREATE INDEX ix_resources_deleted_at ON resources (deleted_at);

CREATE INDEX ix_resources_owner_id ON resources (owner_id);

CREATE INDEX ix_resources_subject_id ON resources (subject_id);

CREATE TABLE bookmarks (
    user_id INTEGER NOT NULL, 
    resource_id INTEGER NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_bookmarks PRIMARY KEY (user_id, resource_id), 
    CONSTRAINT fk_bookmarks_resource_id_resources FOREIGN KEY(resource_id) REFERENCES resources (id) ON DELETE CASCADE, 
    CONSTRAINT fk_bookmarks_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE comments (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    user_id INTEGER NOT NULL, 
    post_id INTEGER, 
    resource_id INTEGER, 
    body TEXT NOT NULL, 
    is_hidden BOOL NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_comments PRIMARY KEY (id), 
    CONSTRAINT ck_comments_one_target CHECK ((post_id IS NULL) <> (resource_id IS NULL)), 
    CONSTRAINT fk_comments_post_id_posts FOREIGN KEY(post_id) REFERENCES posts (id) ON DELETE CASCADE, 
    CONSTRAINT fk_comments_resource_id_resources FOREIGN KEY(resource_id) REFERENCES resources (id) ON DELETE CASCADE, 
    CONSTRAINT fk_comments_user_id_users FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_comments_post_id ON comments (post_id);

CREATE INDEX ix_comments_resource_id ON comments (resource_id);

CREATE TABLE moderation_logs (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    moderator_id INTEGER NOT NULL, 
    resource_id INTEGER NOT NULL, 
    action VARCHAR(30) NOT NULL, 
    reason VARCHAR(1000) NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_moderation_logs PRIMARY KEY (id), 
    CONSTRAINT fk_moderation_logs_moderator_id_users FOREIGN KEY(moderator_id) REFERENCES users (id), 
    CONSTRAINT fk_moderation_logs_resource_id_resources FOREIGN KEY(resource_id) REFERENCES resources (id)
);

CREATE INDEX ix_moderation_logs_resource_id ON moderation_logs (resource_id);

CREATE TABLE resource_files (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    resource_id INTEGER NOT NULL, 
    original_name VARCHAR(255) NOT NULL, 
    stored_name VARCHAR(80) NOT NULL, 
    mime_type VARCHAR(120) NOT NULL, 
    extension VARCHAR(8) NOT NULL, 
    size_bytes INTEGER NOT NULL, 
    checksum_sha256 VARCHAR(64) NOT NULL, 
    uploaded_at DATETIME NOT NULL, 
    CONSTRAINT pk_resource_files PRIMARY KEY (id), 
    CONSTRAINT fk_resource_files_resource_id_resources FOREIGN KEY(resource_id) REFERENCES resources (id) ON DELETE CASCADE, 
    CONSTRAINT uq_resource_files_resource_id UNIQUE (resource_id), 
    CONSTRAINT uq_resource_files_stored_name UNIQUE (stored_name)
);

CREATE INDEX ix_resource_files_extension ON resource_files (extension);

CREATE TABLE resource_tags (
    resource_id INTEGER NOT NULL, 
    tag_id INTEGER NOT NULL, 
    CONSTRAINT pk_resource_tags PRIMARY KEY (resource_id, tag_id), 
    CONSTRAINT fk_resource_tags_resource_id_resources FOREIGN KEY(resource_id) REFERENCES resources (id) ON DELETE CASCADE, 
    CONSTRAINT fk_resource_tags_tag_id_tags FOREIGN KEY(tag_id) REFERENCES tags (id) ON DELETE CASCADE
);

CREATE TABLE downloads (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    user_id INTEGER, 
    resource_id INTEGER NOT NULL, 
    resource_file_id INTEGER NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_downloads PRIMARY KEY (id), 
    CONSTRAINT fk_downloads_resource_file_id_resource_files FOREIGN KEY(resource_file_id) REFERENCES resource_files (id), 
    CONSTRAINT fk_downloads_resource_id_resources FOREIGN KEY(resource_id) REFERENCES resources (id), 
    CONSTRAINT fk_downloads_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_downloads_resource_id ON downloads (resource_id);

INSERT INTO alembic_version (version_num) VALUES ('20325335a64b');

-- Running upgrade 20325335a64b -> 3eb3db355a7f

ALTER TABLE posts MODIFY body_source MEDIUMTEXT NOT NULL;

ALTER TABLE posts MODIFY body_html MEDIUMTEXT NOT NULL;

UPDATE alembic_version SET version_num='3eb3db355a7f' WHERE alembic_version.version_num = '20325335a64b';

-- Running upgrade 3eb3db355a7f -> 96cfe197f911

CREATE TABLE ai_quotas (
    `key` VARCHAR(100) NOT NULL, 
    calls INTEGER NOT NULL, 
    last_called_at DATETIME NOT NULL, 
    CONSTRAINT pk_ai_quotas PRIMARY KEY (`key`)
);

CREATE TABLE ai_chunks (
    id INTEGER NOT NULL AUTO_INCREMENT, 
    resource_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    text TEXT NOT NULL, 
    locator VARCHAR(100) NOT NULL, 
    revision VARCHAR(64) NOT NULL, 
    indexed_at DATETIME NOT NULL, 
    CONSTRAINT pk_ai_chunks PRIMARY KEY (id), 
    CONSTRAINT fk_ai_chunks_resource_id_resources FOREIGN KEY(resource_id) REFERENCES resources (id) ON DELETE CASCADE, 
    CONSTRAINT uq_ai_chunks_resource_id UNIQUE (resource_id, position)
);

CREATE INDEX ix_ai_chunks_resource_id ON ai_chunks (resource_id);

UPDATE alembic_version SET version_num='96cfe197f911' WHERE alembic_version.version_num = '3eb3db355a7f';

