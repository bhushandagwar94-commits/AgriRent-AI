-- ============================================================================
-- AgriRent AI - Supabase Row Level Security (RLS) Policies
-- Execute after supabase_schema.sql in the Supabase SQL Editor.
-- ============================================================================

-- Helper functions to resolve current authenticated profile and role
CREATE OR REPLACE FUNCTION public.current_profile_id()
RETURNS BIGINT AS $$
    SELECT id FROM public.profiles WHERE auth_user_id = auth.uid() LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION public.current_user_role()
RETURNS TEXT AS $$
    SELECT role FROM public.profiles WHERE auth_user_id = auth.uid() LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION public.is_admin()
RETURNS BOOLEAN AS $$
    SELECT COALESCE(public.current_user_role() = 'admin', FALSE);
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- Enable RLS across all tables
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.farmer_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.owner_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.admin_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.states ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.districts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.talukas ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.villages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.locations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_subcategories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_master ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_variants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_specifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_aliases ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_images ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_listings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.listing_availability ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.rental_prices ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.bookings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.booking_status_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.farmer_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.model_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recommendation_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recommendation_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_interactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.model_evaluation_results ENABLE ROW LEVEL SECURITY;

-- 1. Profiles & Role Profiles
CREATE POLICY "Users read own profile or admin" ON public.profiles
    FOR SELECT USING (auth_user_id = auth.uid() OR public.is_admin());

CREATE POLICY "Users update own profile" ON public.profiles
    FOR UPDATE USING (auth_user_id = auth.uid() OR public.is_admin());

CREATE POLICY "Farmer reads/updates own farmer_profile" ON public.farmer_profiles
    FOR ALL USING (user_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Owner reads/updates own owner_profile" ON public.owner_profiles
    FOR ALL USING (user_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Admin reads/manages admin_profiles" ON public.admin_profiles
    FOR ALL USING (public.is_admin());

-- 2. Public Reference Data (Locations + Equipment Reference Catalogue)
CREATE POLICY "Public read locations" ON public.states FOR SELECT USING (TRUE);
CREATE POLICY "Public read districts" ON public.districts FOR SELECT USING (TRUE);
CREATE POLICY "Public read talukas" ON public.talukas FOR SELECT USING (TRUE);
CREATE POLICY "Public read villages" ON public.villages FOR SELECT USING (TRUE);
CREATE POLICY "Public read location records" ON public.locations FOR SELECT USING (TRUE);

CREATE POLICY "Public read categories" ON public.equipment_categories FOR SELECT USING (is_active = TRUE OR public.is_admin());
CREATE POLICY "Admin manage categories" ON public.equipment_categories FOR ALL USING (public.is_admin());

CREATE POLICY "Public read subcategories" ON public.equipment_subcategories FOR SELECT USING (is_active = TRUE OR public.is_admin());
CREATE POLICY "Admin manage subcategories" ON public.equipment_subcategories FOR ALL USING (public.is_admin());

CREATE POLICY "Public read sources" ON public.equipment_sources FOR SELECT USING (TRUE);
CREATE POLICY "Admin manage sources" ON public.equipment_sources FOR ALL USING (public.is_admin());

CREATE POLICY "Public read published catalogue" ON public.equipment_master
    FOR SELECT USING ((is_published = TRUE AND is_archived = FALSE) OR public.is_admin());
CREATE POLICY "Admin manage catalogue" ON public.equipment_master FOR ALL USING (public.is_admin());

CREATE POLICY "Public read variants" ON public.equipment_variants FOR SELECT USING (TRUE);
CREATE POLICY "Admin manage variants" ON public.equipment_variants FOR ALL USING (public.is_admin());

CREATE POLICY "Public read specs" ON public.equipment_specifications FOR SELECT USING (TRUE);
CREATE POLICY "Admin manage specs" ON public.equipment_specifications FOR ALL USING (public.is_admin());

CREATE POLICY "Public read aliases" ON public.equipment_aliases FOR SELECT USING (TRUE);
CREATE POLICY "Admin manage aliases" ON public.equipment_aliases FOR ALL USING (public.is_admin());

CREATE POLICY "Public read equipment images" ON public.equipment_images FOR SELECT USING (TRUE);
CREATE POLICY "Admin manage equipment images" ON public.equipment_images FOR ALL USING (public.is_admin());

-- 3. Rental Marketplace (Strict Owner Isolation + Farmer Booking Isolation)
CREATE POLICY "Public read active listings" ON public.equipment_listings
    FOR SELECT USING (is_active = TRUE OR owner_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Owner insert own listings" ON public.equipment_listings
    FOR INSERT WITH CHECK (owner_id = public.current_profile_id() AND public.current_user_role() IN ('owner', 'admin'));

CREATE POLICY "Owner update/delete own listings" ON public.equipment_listings
    FOR UPDATE USING (owner_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Owner delete own listings" ON public.equipment_listings
    FOR DELETE USING (owner_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Public read availability" ON public.listing_availability FOR SELECT USING (TRUE);
CREATE POLICY "Owner manage availability" ON public.listing_availability
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM public.equipment_listings l
            WHERE l.id = listing_id AND (l.owner_id = public.current_profile_id() OR public.is_admin())
        )
    );

CREATE POLICY "Public read rental_prices" ON public.rental_prices FOR SELECT USING (TRUE);
CREATE POLICY "Owner manage rental_prices" ON public.rental_prices
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM public.equipment_listings l
            WHERE l.id = listing_id AND (l.owner_id = public.current_profile_id() OR public.is_admin())
        )
    );

CREATE POLICY "Booking participants read" ON public.bookings
    FOR SELECT USING (
        farmer_id = public.current_profile_id()
        OR public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.equipment_listings l
            WHERE l.id = equipment_id AND l.owner_id = public.current_profile_id()
        )
    );

CREATE POLICY "Farmer create booking" ON public.bookings
    FOR INSERT WITH CHECK (farmer_id = public.current_profile_id());

CREATE POLICY "Owner or farmer update booking" ON public.bookings
    FOR UPDATE USING (
        farmer_id = public.current_profile_id()
        OR public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.equipment_listings l
            WHERE l.id = equipment_id AND l.owner_id = public.current_profile_id()
        )
    );

CREATE POLICY "Booking history participants read" ON public.booking_status_history
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.bookings b
            JOIN public.equipment_listings l ON l.id = b.equipment_id
            WHERE b.id = booking_id AND (b.farmer_id = public.current_profile_id() OR l.owner_id = public.current_profile_id())
        )
    );

CREATE POLICY "Public read visible reviews" ON public.reviews
    FOR SELECT USING (is_visible = TRUE OR farmer_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Farmer create own review" ON public.reviews
    FOR INSERT WITH CHECK (farmer_id = public.current_profile_id());

-- 4. Machine Learning & Feedback
CREATE POLICY "Farmer manage own preferences" ON public.farmer_preferences
    FOR ALL USING (farmer_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Farmer read own recommendation history" ON public.recommendation_history
    FOR SELECT USING (farmer_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Farmer manage own recommendation feedback" ON public.recommendation_feedback
    FOR ALL USING (farmer_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "User manage own interactions" ON public.equipment_interactions
    FOR ALL USING (user_id = public.current_profile_id() OR public.is_admin());

CREATE POLICY "Public read model versions and evals" ON public.model_versions FOR SELECT USING (TRUE);
CREATE POLICY "Public read model eval results" ON public.model_evaluation_results FOR SELECT USING (TRUE);
