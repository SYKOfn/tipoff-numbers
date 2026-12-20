-- Tip-Off Numbers social layer (owner, 2026-12-20: post in the feed, edit profile and picture, like X).
-- Paste once in Supabase > SQL editor > Run, after accounts_schema.sql. Safe to run again.

-- profiles: public read (handles show on posts), editable name, bio and picture
alter table public.profiles add column if not exists name text check (length(name) <= 40);
alter table public.profiles add column if not exists bio text check (length(bio) <= 160);
alter table public.profiles add column if not exists avatar text check (length(avatar) <= 300);
drop policy if exists "profiles readable" on public.profiles;
create policy "profiles readable" on public.profiles for select using (true);

create table if not exists public.posts (
  id bigint generated always as identity primary key,
  user_id uuid not null references public.profiles on delete cascade default auth.uid(),
  text text not null check (length(btrim(text)) between 1 and 280),
  parent_id bigint references public.posts on delete cascade,
  created timestamptz not null default now(),
  hidden boolean not null default false
);
create index if not exists posts_created on public.posts (created desc);
create index if not exists posts_parent on public.posts (parent_id);
create table if not exists public.likes (
  post_id bigint references public.posts on delete cascade,
  user_id uuid references public.profiles on delete cascade default auth.uid(),
  created timestamptz not null default now(),
  primary key (post_id, user_id)
);
create table if not exists public.follows (
  follower uuid references public.profiles on delete cascade default auth.uid(),
  followee uuid references public.profiles on delete cascade,
  created timestamptz not null default now(),
  primary key (follower, followee),
  check (follower <> followee)
);
create table if not exists public.reports (
  post_id bigint references public.posts on delete cascade,
  user_id uuid references public.profiles on delete cascade default auth.uid(),
  reason text check (length(reason) <= 200),
  created timestamptz not null default now(),
  primary key (post_id, user_id)
);
alter table public.posts enable row level security;
alter table public.likes enable row level security;
alter table public.follows enable row level security;
alter table public.reports enable row level security;

drop policy if exists "posts readable" on public.posts;
create policy "posts readable" on public.posts for select using (not hidden or user_id = auth.uid());
drop policy if exists "post as me" on public.posts;
create policy "post as me" on public.posts for insert with check (user_id = auth.uid() and not hidden);
drop policy if exists "delete my post" on public.posts;
create policy "delete my post" on public.posts for delete using (user_id = auth.uid());
drop policy if exists "likes readable" on public.likes;
create policy "likes readable" on public.likes for select using (true);
drop policy if exists "like as me" on public.likes;
create policy "like as me" on public.likes for insert with check (user_id = auth.uid());
drop policy if exists "unlike" on public.likes;
create policy "unlike" on public.likes for delete using (user_id = auth.uid());
drop policy if exists "follows readable" on public.follows;
create policy "follows readable" on public.follows for select using (true);
drop policy if exists "follow as me" on public.follows;
create policy "follow as me" on public.follows for insert with check (follower = auth.uid());
drop policy if exists "unfollow" on public.follows;
create policy "unfollow" on public.follows for delete using (follower = auth.uid());
drop policy if exists "report as me" on public.reports;
create policy "report as me" on public.reports for insert with check (user_id = auth.uid());

-- house rules in the database: predictions talk only (no links, bookmakers or betting advice), and a rate limit
create or replace function public.post_guard() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.text ~* '(https?://|www\.|\.(com|net|io|gg|me|bet)\b|t\.me|discord|promo ?code|bonus|bet ?on\b|lock of|take the (over|under)|hammer|parlay|sportsbook|draftkings|fanduel|betmgm|caesars|pinnacle|winamax|bet365|stake\.com|\bodds\b|\bunits?\b)' then
    raise exception 'house rules: no links, bookmakers or betting advice';
  end if;
  if exists (select 1 from posts where user_id = new.user_id and created > now() - interval '20 seconds') then
    raise exception 'slow down: one post every 20 seconds';
  end if;
  if (select count(*) from posts where user_id = new.user_id and created > now() - interval '1 day') >= 30 then
    raise exception 'daily limit: 30 posts';
  end if;
  return new;
end $$;
drop trigger if exists post_guard on public.posts;
create trigger post_guard before insert on public.posts for each row execute function public.post_guard();

-- three reports hide a post until the owner looks (Table editor > posts > hidden)
create or replace function public.report_hide() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if (select count(*) from reports where post_id = new.post_id) >= 3 then
    update posts set hidden = true where id = new.post_id;
  end if;
  return new;
end $$;
drop trigger if exists report_hide on public.reports;
create trigger report_hide after insert on public.reports for each row execute function public.report_hide();

-- profile pictures: public bucket, 300 KB, images only, each user writes only their own folder
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('avatars', 'avatars', true, 307200, array['image/jpeg','image/png','image/webp'])
on conflict (id) do update set public = true, file_size_limit = 307200, allowed_mime_types = array['image/jpeg','image/png','image/webp'];
drop policy if exists "avatar read" on storage.objects;
create policy "avatar read" on storage.objects for select using (bucket_id = 'avatars');
drop policy if exists "avatar write" on storage.objects;
create policy "avatar write" on storage.objects for insert with check (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "avatar update" on storage.objects;
create policy "avatar update" on storage.objects for update using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "avatar delete" on storage.objects;
create policy "avatar delete" on storage.objects for delete using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);
