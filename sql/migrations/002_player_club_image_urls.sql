-- 9ARTAGI migration 002: player photos and club logos

ALTER TABLE public.dim_player
    ADD COLUMN IF NOT EXISTS photo_url TEXT;

ALTER TABLE public.dim_club
    ADD COLUMN IF NOT EXISTS logo_url TEXT;
