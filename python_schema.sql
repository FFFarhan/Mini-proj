-- Create users table (replaces auth.users from Supabase)  
CREATE TABLE IF NOT EXISTS public.users (  
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),  
  email TEXT UNIQUE NOT NULL,  
  display_name TEXT NOT NULL,  
  hashed_password TEXT NOT NULL,  
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),  
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()  
);  
  
-- Create profiles table  
CREATE TABLE IF NOT EXISTS public.profiles (  
  id UUID PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,  
  display_name TEXT NOT NULL,  
  email TEXT NOT NULL,  
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),  
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()  
);  
  
-- Create study_sets table  
CREATE TABLE IF NOT EXISTS public.study_sets (  
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),  
  user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,  
  title TEXT NOT NULL,  
  description TEXT,  
  is_public BOOLEAN DEFAULT FALSE,  
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),  
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()  
);  
  
-- Create flashcards table  
CREATE TABLE IF NOT EXISTS public.flashcards (  
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),  
  study_set_id UUID NOT NULL REFERENCES public.study_sets(id) ON DELETE CASCADE,  
  front_text TEXT NOT NULL,  
  back_text TEXT NOT NULL,  
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),  
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()  
);  
  
-- Create uploaded_files table  
CREATE TABLE IF NOT EXISTS public.uploaded_files (  
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),  
  user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,  
  filename TEXT NOT NULL,  
  file_url TEXT NOT NULL,  
  file_type TEXT NOT NULL,  
  file_size INTEGER NOT NULL,  
  processed BOOLEAN DEFAULT FALSE,  
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()  
);
