export interface User {
  user_id: string;
  email: string;
  age_range?: string;
  gender?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Job {
  id: number;
  job_id?: number;
  title: string;
  application_name?: string;
  company_name: string;
  company_address?: string;
  company_phone?: string;
  company_email?: string;
  description?: string;
  requirements?: string;
  benefits?: string;
  salary?: string;
  hourly_wage_min?: number;
  hourly_wage_max?: number;
  monthly_salary_min?: number;
  monthly_salary_max?: number;
  min_salary?: number;
  max_salary?: number;
  pref_cd?: number;
  city_cd?: number;
  prefecture_id: number;
  city_id: number;
  prefecture_name: string;
  city_name: string;
  station_cd?: number;
  work_location?: string;
  employment_type: string;
  employment_type_name: string;
  working_hours?: string;
  hours?: string;
  area?: string;
  welfare?: string;
  requirement?: string;
  url?: string;
  feature_codes?: string;
  features?: Feature[];
  score?: number;
  application_deadline?: string;
  created_at: string;
  updated_at: string;
}

export interface Prefecture {
  id: number;
  pref_cd?: number;
  name: string;
  region?: string;
  url_segment?: string;
}

export interface City {
  id: number;
  city_cd?: number;
  pref_cd?: number;
  prefecture_id: number;
  name: string;
  pref_name?: string;
  latitude?: number;
  longitude?: number;
}

export interface EmploymentType {
  id: number;
  employment_type_cd?: number;
  name: string;
  group_cd?: string;
}

export interface SalaryType {
  id: number;
  salary_type_cd?: number;
  name: string;
}

export interface Feature {
  id: number;
  feature_cd?: number;
  name: string;
  group_name?: string;
  is_enabled?: boolean;
}

export interface UserProfile {
  id: number;
  user_id?: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  birth_date: string;
  gender: number;
  prefecture_id: number;
  city_id: number;
  address: string;
  nearest_station: string;
  education_level: string;
  work_experience: string;
  skills: string;
  self_introduction: string;
  desired_job_types: number[];
  desired_salary_min: number;
  desired_working_hours: string;
  avatar_url: string;
  applied_pref_cds?: string;
  applied_city_cds?: string;
  applied_occupation_cd1s?: string;
  total_applications?: number;
  avg_applied_score?: number;
  first_application_at?: string;
  last_application_at?: string;
  profile_updated_at?: string;
  created_at: string;
  updated_at: string;
}

export interface UserAction {
  action_id: string;
  user_id: string;
  job_id: number;
  action_type: 'open' | 'click' | 'applied';
  source_type: 'email' | 'direct' | 'search';
  action_date: string;
}

export interface SearchFilters {
  prefecture?: number;
  city?: number;
  employment_type?: number;
  salary_type?: number;
  min_salary?: number;
  max_salary?: number;
  features?: number[];
  keyword?: string;
  occupation?: number;
  page?: number;
  per_page?: number;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export interface SearchResults {
  jobs: Job[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: {
    type: string;
    title: string;
    detail: string;
    status: number;
  };
  message?: string;
}

export interface PaginationParams {
  page?: number;
  per_page?: number;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export interface JobApplication {
  id: number;
  job_id: number;
  user_id: string;
  message: string;
  status: 'pending' | 'accepted' | 'rejected' | 'cancelled';
  applied_at: string;
  updated_at: string;
  job?: Job;
}

export interface AuthUser {
  id: number;
  email: string;
  first_name?: string;
  last_name?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
  remember_me?: boolean;
}

export interface RegisterData {
  email: string;
  password: string;
  password_confirmation: string;
  first_name?: string;
  last_name?: string;
  age_range?: string;
  gender?: number;
  terms_accepted: boolean;
}

export interface MasterData {
  prefectures: Prefecture[];
  cities: City[];
  employment_types: EmploymentType[];
  salary_types: SalaryType[];
  features: Feature[];
  job_types: Array<{ id: number; name: string }>;
}