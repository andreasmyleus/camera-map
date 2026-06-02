create table if not exists image_reports (
    id uuid primary key default gen_random_uuid(),
    image_id uuid not null references images(id) on delete cascade,
    reason text,
    created_at timestamptz not null default now()
);
