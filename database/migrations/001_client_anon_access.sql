-- Accès en lecture seule pour le client PySide6 via l'API Supabase (clé anon).
-- Le collector se connecte avec le rôle postgres (propriétaire des tables) :
-- la RLS ne s'applique pas à lui, ses écritures ne changent pas.

begin;

-- 1. Aucun droit d'écriture pour les rôles de l'API, y compris sur les futures tables.
revoke insert, update, delete, truncate, references, trigger
    on all tables in schema public from anon, authenticated;

alter default privileges in schema public
    revoke insert, update, delete, truncate, references, trigger
    on tables from anon, authenticated;

-- 2. RLS activée partout. Sans policy, une table n'est pas lisible via l'API.
alter table public.players          enable row level security;
alter table public.players_ranks    enable row level security;
alter table public.all_matches_id   enable row level security;
alter table public.summoner_rift    enable row level security;
alter table public.aram             enable row level security;
alter table public.arena            enable row level security;
alter table public.summoner_spells  enable row level security;
alter table public.runes_reforged   enable row level security;
alter table public.arena_augments   enable row level security;
alter table public.remaining        enable row level security;

-- 3. Lecture autorisée pour les tables utilisées par le client (pas "remaining").
do $$
declare
    t text;
begin
    foreach t in array array[
        'players', 'players_ranks', 'all_matches_id', 'summoner_rift', 'aram',
        'arena', 'summoner_spells', 'runes_reforged', 'arena_augments'
    ] loop
        execute format('drop policy if exists "lecture client" on public.%I', t);
        execute format(
            'create policy "lecture client" on public.%I for select to anon using (true)', t
        );
    end loop;
end $$;

-- 4. Requêtes que l'API REST ne sait pas exprimer seule (jointures, agrégats).

-- N derniers matchs d'un joueur, tous modes confondus : colonnes du match + du participant.
create or replace function public.get_match_history(p_puuid text, p_limit int default 20)
returns jsonb
language sql
stable
set search_path = public
as $$
    -- On choisit d'abord les N matchs, puis on ne convertit en JSON que ceux-là.
    with recent as (
        select x.src, m."matchId", m."gameCreation"
        from (
            select 'sr' as src, "matchId" from summoner_rift where puuid = p_puuid
            union all
            select 'aram', "matchId" from aram where puuid = p_puuid
            union all
            select 'arena', "matchId" from arena where puuid = p_puuid
        ) x
        join all_matches_id m on m."matchId" = x."matchId"
        order by m."gameCreation" desc
        limit p_limit
    )
    select coalesce(
        jsonb_agg(
            to_jsonb(m) || coalesce(to_jsonb(s), to_jsonb(a), to_jsonb(r))
            order by rc."gameCreation" desc
        ),
        '[]'::jsonb
    )
    from recent rc
    join all_matches_id m on m."matchId" = rc."matchId"
    left join summoner_rift s on rc.src = 'sr' and s."matchId" = rc."matchId" and s.puuid = p_puuid
    left join aram a on rc.src = 'aram' and a."matchId" = rc."matchId" and a.puuid = p_puuid
    left join arena r on rc.src = 'arena' and r."matchId" = rc."matchId" and r.puuid = p_puuid;
$$;

-- Stats agrégées par champion en Faille de l'invocateur.
create or replace function public.get_champion_performance_sr(p_puuid text, p_limit int default 3)
returns table (
    "championName" varchar,
    games bigint,
    wins bigint,
    avg_kills numeric,
    avg_deaths numeric,
    avg_assists numeric,
    avg_kda numeric,
    avg_damage numeric
)
language sql
stable
set search_path = public
as $$
    select
        "championName",
        count(*),
        sum(win::int),
        round(avg(kills)::numeric, 1),
        round(avg(deaths)::numeric, 1),
        round(avg(assists)::numeric, 1),
        round(avg(kda)::numeric, 2),
        round(avg("totalDamageDealtToChampions")::numeric, 0)
    from summoner_rift
    where puuid = p_puuid
    group by "championName"
    order by count(*) desc
    limit p_limit;
$$;

grant execute on function public.get_match_history(text, int) to anon;
grant execute on function public.get_champion_performance_sr(text, int) to anon;

commit;
