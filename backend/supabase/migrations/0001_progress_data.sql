create table if not exists public.progress_entries (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    profile_name text not null,
    theme text not null,
    correct boolean not null,
    points integer not null,
    difficulty text not null,
    created_at timestamptz not null default now()
);

create index if not exists progress_entries_owner_profile_created_idx
    on public.progress_entries (user_id, profile_name, created_at);

alter table public.progress_entries enable row level security;
create policy "Users manage their own progress"
    on public.progress_entries
    for all
    to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

create table if not exists public.adaptive_performance (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    profile_name text not null,
    theme text not null,
    correct boolean not null,
    created_at timestamptz not null default now()
);

create index if not exists adaptive_performance_owner_profile_theme_created_idx
    on public.adaptive_performance (user_id, profile_name, theme, created_at desc);

alter table public.adaptive_performance enable row level security;
create policy "Users manage their own adaptive performance"
    on public.adaptive_performance
    for all
    to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

grant all on public.progress_entries, public.adaptive_performance to service_role;
