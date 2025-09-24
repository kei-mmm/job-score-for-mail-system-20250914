'use client';

import { useState, useEffect } from 'react';
import {
  UserIcon,
  EnvelopeIcon,
  PhoneIcon,
  MapPinIcon,
  CalendarDaysIcon,
  AcademicCapIcon,
  BriefcaseIcon,
  DocumentTextIcon
} from '@heroicons/react/24/outline';
import { UserProfile } from '@/types';
import { apiClient } from '@/lib/api';
import Button from '@/components/common/Button';
import LoadingSpinner from '@/components/common/LoadingSpinner';

interface ProfileFormProps {
  onSave?: (profile: UserProfile) => void;
}

export default function ProfileForm({ onSave }: ProfileFormProps) {
  const [profile, setProfile] = useState<UserProfile>({
    id: 0,
    email: '',
    first_name: '',
    last_name: '',
    phone: '',
    birth_date: '',
    gender: 1,
    prefecture_id: 0,
    city_id: 0,
    address: '',
    nearest_station: '',
    education_level: '',
    work_experience: '',
    skills: '',
    self_introduction: '',
    desired_job_types: [],
    desired_salary_min: 0,
    desired_working_hours: '',
    avatar_url: '',
    created_at: '',
    updated_at: '',
  });

  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [masterData, setMasterData] = useState<{
    prefectures: Array<{ id: number; name: string }>;
    cities: Array<{ id: number; name: string; prefecture_id: number }>;
    job_types: Array<{ id: number; name: string }>;
  }>({
    prefectures: [],
    cities: [],
    job_types: []
  });

  useEffect(() => {
    loadProfileAndMasterData();
  }, []);

  const loadProfileAndMasterData = async () => {
    setIsLoading(true);
    try {
      const [profileResponse, masterResponse] = await Promise.all([
        apiClient.getUserProfile(),
        apiClient.getMasterData()
      ]);

      if (profileResponse.success && profileResponse.data) {
        setProfile(profileResponse.data);
      }

      if (masterResponse.success && masterResponse.data) {
        setMasterData(masterResponse.data);
      }
    } catch (error) {
      console.error('Failed to load profile data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleInputChange = (field: keyof UserProfile, value: any) => {
    setProfile(prev => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: '' }));
    }
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!profile.first_name.trim()) {
      newErrors.first_name = '名前を入力してください';
    }
    if (!profile.last_name.trim()) {
      newErrors.last_name = '苗字を入力してください';
    }
    if (!profile.email.trim()) {
      newErrors.email = 'メールアドレスを入力してください';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(profile.email)) {
      newErrors.email = '有効なメールアドレスを入力してください';
    }
    if (profile.phone && !/^[0-9-+\s]*$/.test(profile.phone)) {
      newErrors.phone = '有効な電話番号を入力してください';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    setIsSaving(true);
    try {
      const response = await apiClient.updateUserProfile(profile);
      if (response.success && response.data) {
        setProfile(response.data);
        onSave?.(response.data);
        alert('プロフィールを更新しました');
      } else {
        alert('プロフィールの更新に失敗しました');
      }
    } catch (error) {
      console.error('Profile update error:', error);
      alert('プロフィールの更新中にエラーが発生しました');
    } finally {
      setIsSaving(false);
    }
  };

  const availableCities = masterData.cities.filter(city =>
    city.prefecture_id === profile.prefecture_id
  );

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-8">
      {/* Basic Information */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-6 flex items-center">
          <UserIcon className="h-5 w-5 mr-2" />
          基本情報
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              苗字 *
            </label>
            <input
              type="text"
              value={profile.last_name}
              onChange={(e) => handleInputChange('last_name', e.target.value)}
              className={`w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                errors.last_name ? 'border-red-500' : 'border-gray-300'
              }`}
              placeholder="田中"
            />
            {errors.last_name && (
              <p className="text-red-500 text-xs mt-1">{errors.last_name}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              名前 *
            </label>
            <input
              type="text"
              value={profile.first_name}
              onChange={(e) => handleInputChange('first_name', e.target.value)}
              className={`w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                errors.first_name ? 'border-red-500' : 'border-gray-300'
              }`}
              placeholder="太郎"
            />
            {errors.first_name && (
              <p className="text-red-500 text-xs mt-1">{errors.first_name}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              メールアドレス *
            </label>
            <input
              type="email"
              value={profile.email}
              onChange={(e) => handleInputChange('email', e.target.value)}
              className={`w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                errors.email ? 'border-red-500' : 'border-gray-300'
              }`}
              placeholder="example@email.com"
            />
            {errors.email && (
              <p className="text-red-500 text-xs mt-1">{errors.email}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              電話番号
            </label>
            <input
              type="tel"
              value={profile.phone}
              onChange={(e) => handleInputChange('phone', e.target.value)}
              className={`w-full border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                errors.phone ? 'border-red-500' : 'border-gray-300'
              }`}
              placeholder="090-1234-5678"
            />
            {errors.phone && (
              <p className="text-red-500 text-xs mt-1">{errors.phone}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              生年月日
            </label>
            <input
              type="date"
              value={profile.birth_date}
              onChange={(e) => handleInputChange('birth_date', e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              性別
            </label>
            <select
              value={profile.gender}
              onChange={(e) => handleInputChange('gender', parseInt(e.target.value))}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value={1}>男性</option>
              <option value={2}>女性</option>
              <option value={9}>その他・回答しない</option>
            </select>
          </div>
        </div>
      </div>

      {/* Address Information */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-6 flex items-center">
          <MapPinIcon className="h-5 w-5 mr-2" />
          住所情報
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              都道府県
            </label>
            <select
              value={profile.prefecture_id}
              onChange={(e) => {
                const prefectureId = parseInt(e.target.value);
                handleInputChange('prefecture_id', prefectureId);
                handleInputChange('city_id', 0); // Reset city when prefecture changes
              }}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value={0}>選択してください</option>
              {masterData.prefectures.map(prefecture => (
                <option key={prefecture.id} value={prefecture.id}>
                  {prefecture.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              市区町村
            </label>
            <select
              value={profile.city_id}
              onChange={(e) => handleInputChange('city_id', parseInt(e.target.value))}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              disabled={!profile.prefecture_id}
            >
              <option value={0}>選択してください</option>
              {availableCities.map(city => (
                <option key={city.id} value={city.id}>
                  {city.name}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              住所
            </label>
            <input
              type="text"
              value={profile.address}
              onChange={(e) => handleInputChange('address', e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="1-2-3 番地、マンション名など"
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              最寄り駅
            </label>
            <input
              type="text"
              value={profile.nearest_station}
              onChange={(e) => handleInputChange('nearest_station', e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="JR山手線 新宿駅"
            />
          </div>
        </div>
      </div>

      {/* Work Preferences */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-6 flex items-center">
          <BriefcaseIcon className="h-5 w-5 mr-2" />
          希望条件
        </h3>

        <div className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              希望職種
            </label>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              {masterData.job_types.map(jobType => (
                <label key={jobType.id} className="flex items-center">
                  <input
                    type="checkbox"
                    checked={profile.desired_job_types.includes(jobType.id)}
                    onChange={(e) => {
                      const newJobTypes = e.target.checked
                        ? [...profile.desired_job_types, jobType.id]
                        : profile.desired_job_types.filter(id => id !== jobType.id);
                      handleInputChange('desired_job_types', newJobTypes);
                    }}
                    className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                  />
                  <span className="ml-2 text-sm text-gray-900">{jobType.name}</span>
                </label>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              希望最低時給（円）
            </label>
            <input
              type="number"
              min="0"
              value={profile.desired_salary_min || ''}
              onChange={(e) => handleInputChange('desired_salary_min', parseInt(e.target.value) || 0)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="1000"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              希望勤務時間
            </label>
            <textarea
              value={profile.desired_working_hours}
              onChange={(e) => handleInputChange('desired_working_hours', e.target.value)}
              rows={3}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="平日 9:00-17:00、土日祝日休み など"
            />
          </div>
        </div>
      </div>

      {/* Experience & Skills */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-6 flex items-center">
          <AcademicCapIcon className="h-5 w-5 mr-2" />
          経験・スキル
        </h3>

        <div className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              学歴
            </label>
            <select
              value={profile.education_level}
              onChange={(e) => handleInputChange('education_level', e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="">選択してください</option>
              <option value="中学校卒業">中学校卒業</option>
              <option value="高等学校卒業">高等学校卒業</option>
              <option value="専門学校卒業">専門学校卒業</option>
              <option value="短期大学卒業">短期大学卒業</option>
              <option value="大学卒業">大学卒業</option>
              <option value="大学院卒業">大学院卒業</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              職歴・経験
            </label>
            <textarea
              value={profile.work_experience}
              onChange={(e) => handleInputChange('work_experience', e.target.value)}
              rows={4}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="これまでの職歴や経験について記載してください..."
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              スキル・資格
            </label>
            <textarea
              value={profile.skills}
              onChange={(e) => handleInputChange('skills', e.target.value)}
              rows={3}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="お持ちのスキルや資格について記載してください..."
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              自己紹介
            </label>
            <textarea
              value={profile.self_introduction}
              onChange={(e) => handleInputChange('self_introduction', e.target.value)}
              rows={4}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="ご自身についてアピールしたいことを記載してください..."
            />
          </div>
        </div>
      </div>

      {/* Submit Button */}
      <div className="flex justify-end">
        <Button
          type="submit"
          variant="primary"
          size="lg"
          disabled={isSaving}
          loading={isSaving}
          className="px-8"
        >
          プロフィールを更新
        </Button>
      </div>
    </form>
  );
}