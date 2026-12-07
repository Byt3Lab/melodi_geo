// @ts-nocheck
import { MelodiStore } from '/static/base/melodiJS/index.js';

const API_BASE = '/api/melodi_geo';

function unwrapData(res: any, fallback: any = []): any {
  if (!res) return fallback;
  if (typeof res === 'object' && 'data' in res && res.data !== undefined) {
    return res.data;
  }
  return res;
}

function extractError(err: any, fallback: string): string {
  return (
    err?.data?.error?.message ||
    err?.response?.error?.message ||
    err?.message ||
    fallback
  );
}

export const store = new MelodiStore({
  state: {
    activeTab: 'countries', // countries | regions | cities | zones
    stats: {
      countries: 0,
      regions: 0,
      cities: 0,
      zones: 0,
    },
    countries: [] as any[],
    regions: [] as any[],
    cities: [] as any[],
    zones: [] as any[],
    allCountries: [] as any[],
    filterRegions: [] as any[],
    search: '',
    filterCountryId: '',
    filterRegionId: '',
    loading: false,
    saving: false,
    seeding: false,
    error: null as string | null,
    notice: null as string | null,
  },

  mutations: {
    SET_TAB(state, tab: string) {
      state.activeTab = ['countries', 'regions', 'cities', 'zones'].includes(tab) ? tab : 'countries';
    },
    SET_STATS(state, stats: any) {
      state.stats = {
        countries: Number(stats?.countries || 0),
        regions: Number(stats?.regions || 0),
        cities: Number(stats?.cities || 0),
        zones: Number(stats?.zones || 0),
      };
    },
    SET_COUNTRIES(state, items: any[]) {
      state.countries = Array.isArray(items) ? items : [];
    },
    SET_ALL_COUNTRIES(state, items: any[]) {
      state.allCountries = Array.isArray(items) ? items : [];
    },
    SET_REGIONS(state, items: any[]) {
      state.regions = Array.isArray(items) ? items : [];
    },
    SET_FILTER_REGIONS(state, items: any[]) {
      state.filterRegions = Array.isArray(items) ? items : [];
    },
    SET_CITIES(state, items: any[]) {
      state.cities = Array.isArray(items) ? items : [];
    },
    SET_ZONES(state, items: any[]) {
      state.zones = Array.isArray(items) ? items : [];
    },
    SET_SEARCH(state, val: string) {
      state.search = val || '';
    },
    SET_FILTER_COUNTRY(state, val: string) {
      state.filterCountryId = val || '';
      state.filterRegionId = '';
    },
    SET_FILTER_REGION(state, val: string) {
      state.filterRegionId = val || '';
    },
    SET_LOADING(state, flag: boolean) {
      state.loading = Boolean(flag);
    },
    SET_SAVING(state, flag: boolean) {
      state.saving = Boolean(flag);
    },
    SET_SEEDING(state, flag: boolean) {
      state.seeding = Boolean(flag);
    },
    SET_ERROR(state, err: string | null) {
      state.error = err;
    },
    SET_NOTICE(state, msg: string | null) {
      state.notice = msg;
    },
  },

  actions: {
    async fetchStats({ commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      try {
        const res = await api.get(`${API_BASE}/stats`, { notifyOnError: false });
        commit('SET_STATS', unwrapData(res, {}));
      } catch (_err) {
        // Non-blocking stats refresh
      }
    },

    async fetchCountryOptions({ commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      try {
        const res = await api.get(`${API_BASE}/countries?limit=300`, { notifyOnError: false });
        commit('SET_ALL_COUNTRIES', unwrapData(res, []));
      } catch (_err) {
        // Non-blocking
      }
    },

    async fetchRegionOptions({ commit }: any, countryId: string) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      try {
        const qs = countryId ? `?country_id=${encodeURIComponent(countryId)}&limit=300` : '?limit=300';
        const res = await api.get(`${API_BASE}/regions${qs}`, { notifyOnError: false });
        commit('SET_FILTER_REGIONS', unwrapData(res, []));
      } catch (_err) {
        commit('SET_FILTER_REGIONS', []);
      }
    },

    async fetchCurrentTab({ state, commit, dispatch }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;

      commit('SET_LOADING', true);
      commit('SET_ERROR', null);

      try {
        const params = new URLSearchParams();
        params.set('limit', '200');
        if (state.search.trim()) params.set('search', state.search.trim());

        if (state.activeTab === 'countries') {
          const res = await api.get(`${API_BASE}/countries?${params.toString()}`, { notifyOnError: false });
          commit('SET_COUNTRIES', unwrapData(res, []));
        } else if (state.activeTab === 'regions') {
          if (state.filterCountryId) params.set('country_id', state.filterCountryId);
          const res = await api.get(`${API_BASE}/regions?${params.toString()}`, { notifyOnError: false });
          commit('SET_REGIONS', unwrapData(res, []));
        } else if (state.activeTab === 'cities') {
          if (state.filterCountryId) params.set('country_id', state.filterCountryId);
          if (state.filterRegionId) params.set('region_id', state.filterRegionId);
          const res = await api.get(`${API_BASE}/cities?${params.toString()}`, { notifyOnError: false });
          commit('SET_CITIES', unwrapData(res, []));
        } else if (state.activeTab === 'zones') {
          const res = await api.get(`${API_BASE}/zones?${params.toString()}`, { notifyOnError: false });
          commit('SET_ZONES', unwrapData(res, []));
        }

        await dispatch('fetchStats');
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement des données géographiques.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async saveEntity({ commit, dispatch }: any, { type, id, payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        const endpoints: Record<string, string> = {
          countries: `${API_BASE}/countries`,
          regions: `${API_BASE}/regions`,
          cities: `${API_BASE}/cities`,
          zones: `${API_BASE}/zones`,
        };
        const base = endpoints[type];
        if (id) {
          await api.put(`${base}/${encodeURIComponent(String(id))}`, payload, {
            notifyOnSuccess: successMessage || undefined,
          });
        } else {
          await api.post(base, payload, {
            notifyOnSuccess: successMessage || undefined,
          });
        }
        commit('SET_NOTICE', successMessage || null);
        await dispatch('fetchCountryOptions');
        await dispatch('fetchCurrentTab');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Enregistrement impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async deleteEntity({ commit, dispatch }: any, { type, id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        const endpoints: Record<string, string> = {
          countries: `${API_BASE}/countries`,
          regions: `${API_BASE}/regions`,
          cities: `${API_BASE}/cities`,
          zones: `${API_BASE}/zones`,
        };
        const base = endpoints[type];
        await api.delete(`${base}/${encodeURIComponent(String(id))}`, {
          notifyOnSuccess: successMessage || undefined,
        });
        commit('SET_NOTICE', successMessage || null);
        await dispatch('fetchCountryOptions');
        await dispatch('fetchCurrentTab');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },

    async seedDefaults({ commit, dispatch }: any, successMessage: string) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_SEEDING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/seed`, {}, { notifyOnSuccess: successMessage || undefined });
        commit('SET_NOTICE', successMessage || null);
        await dispatch('fetchCountryOptions');
        await dispatch('fetchCurrentTab');
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Initialisation impossible.'));
      } finally {
        commit('SET_SEEDING', false);
      }
    },
  },
});
