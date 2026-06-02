create table if not exists captures (
    id uuid primary key default gen_random_uuid(),
    captured_at timestamptz,
    camera text,
    raw_object_path text,
    status text not null default 'uploaded'
        check (status in ('uploaded', 'processing', 'done', 'failed')),
    created_at timestamptz not null default now()
);

create table if not exists sequences (
    id uuid primary key default gen_random_uuid(),
    capture_id uuid not null references captures(id) on delete cascade,
    name text,
    road_ref text,
    created_at timestamptz not null default now()
);

create table if not exists images (
    id uuid primary key default gen_random_uuid(),
    sequence_id uuid not null references sequences(id) on delete cascade,
    seq_index integer not null,
    geom geography(Point, 4326) not null,
    captured_at timestamptz,
    heading double precision,
    altitude double precision,
    original_path text,
    masked_path text,
    tiles_prefix text,
    width integer,
    height integer,
    is_masked boolean not null default false
);

create table if not exists image_edges (
    from_image_id uuid not null references images(id) on delete cascade,
    to_image_id uuid not null references images(id) on delete cascade,
    kind text not null check (kind in ('sequence', 'spatial')),
    distance_m double precision,
    bearing double precision,
    primary key (from_image_id, to_image_id, kind)
);

create table if not exists processing_jobs (
    id uuid primary key default gen_random_uuid(),
    capture_id uuid not null references captures(id) on delete cascade,
    kind text not null,
    status text not null default 'pending',
    error text,
    created_at timestamptz not null default now()
);

create index if not exists images_geom_gix on images using gist (geom);
create index if not exists images_sequence_idx on images (sequence_id, seq_index);
