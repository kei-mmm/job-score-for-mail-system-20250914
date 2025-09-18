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
  job_id: number;
  application_name: string;
  company_name: string;
  salary: string;
  min_salary: number;
  max_salary: number;
  pref_cd: number;
  city_cd: number;
  station_cd: number;
  employment_type: string;
  hours: string;
  area: string;
  welfare?: string;
  requirement?: string;
  url: string;
  feature_codes: string;
  score: number;
  created_at: string;
  updated_at: string;
}

export interface Prefecture {
  pref_cd: number;
  name: string;
  region: string;
  url_segment: string;
}

export interface City {
  city_cd: number;
  pref_cd: number;
  name: string;
  pref_name: string;
  latitude: number;
  longitude: number;
}

export interface EmploymentType {
  employment_type_cd: number;
  name: string;
  group_cd: string;
}

export interface SalaryType {
  salary_type_cd: number;
  name: string;
}

export interface Feature {
  feature_cd: number;
  name: string;
  group_name: string;
  is_enabled: boolean;
}

export interface UserProfile {
  user_id: string;
  applied_pref_cds?: string;
  applied_city_cds?: string;
  applied_occupation_cd1s?: string;
  total_applications: number;
  avg_applied_score?: number;
  first_application_at?: string;
  last_application_at?: string;
  profile_updated_at?: string;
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