import{createApp as b}from"/static/base/melodiJS/index.js";import{store as o}from"./store.js";import{router as d}from"./router.js";function m(){const s=document.getElementById("melodi-geo-i18n");if(!s)return{};try{return JSON.parse(s.textContent||"{}")}catch{return{}}}function u(s,i){const l=window._url;if(typeof l=="function")return l("icons",i?{name:s,fill:i}:{name:s});const a=new URLSearchParams({name:s});return i&&a.set("fill",i),`/static_base_icons?${a.toString()}`}function c(){if(!document.getElementById("melodi-geo-app"))return;const i=m();let l=null;const a=b({store:o,router:d,data(){return{labels:i,modalOpen:!1,editingId:null,form:{code_iso:"",code_iso2:"",name:"",phone_code:"",default_currency_code:"XAF",country_id:"",region_id:"",code:"",postal_code:"",description:"",country_ids_text:"",is_active:!0}}},computed:{activeItems(){const t=this.$store.state.activeTab;return t==="regions"?this.$store.state.regions:t==="cities"?this.$store.state.cities:t==="zones"?this.$store.state.zones:this.$store.state.countries},newButtonLabel(){const t=this.$store.state.activeTab;return t==="regions"?this.labels.newRegion||"Nouvelle r\xE9gion":t==="cities"?this.labels.newCity||"Nouvelle ville":t==="zones"?this.labels.newZone||"Nouvelle zone":this.labels.newCountry||"Nouveau pays"},modalTitle(){return this.editingId?this.labels.edit||"Modifier":this.newButtonLabel}},template:`
      <div>
        <!-- En-t\xEAte Mobile-First -->
        <div class="d-flex flex-column flex-md-row justify-content-between align-items-stretch align-items-md-center gap-3 mb-3">
          <div>
            <h1 class="h4 fw-bold mb-1">[[ labels.title ]]</h1>
            <p class="text-muted small mb-0">[[ labels.subtitle ]]</p>
          </div>
          <div class="d-flex flex-column flex-sm-row gap-2">
            <button type="button"
                    class="ds-btn ds-btn-outline ds-btn-sm"
                    :disabled="$store.state.seeding"
                    @click="onSeed">
              <img :src="icon('auto_fix_high')" alt="" width="16" height="16">
              <span>[[ labels.seedDefaults ]]</span>
            </button>
            <button type="button"
                    class="ds-btn ds-btn-secondary ds-btn-sm"
                    :disabled="$store.state.loading"
                    @click="$store.dispatch('fetchCurrentTab')">
              <img :src="icon('refresh')" alt="" width="16" height="16">
              <span>[[ labels.refresh ]]</span>
            </button>
            <button type="button"
                    class="ds-btn ds-btn-primary ds-btn-sm"
                    @click="openCreateModal">
              <img :src="icon('add', 'white')" alt="" width="16" height="16">
              <span>[[ newButtonLabel ]]</span>
            </button>
          </div>
        </div>

        <!-- Alertes -->
        <div v-if="$store.state.error" class="ds-alert ds-alert-danger mb-3 d-flex justify-content-between align-items-center">
          <span>[[ $store.state.error ]]</span>
          <button type="button" class="ds-close-btn" @click="$store.commit('SET_ERROR', null)">\u2715</button>
        </div>

        <!-- KPIs cliquables (Mobile-First : 2x2 mobile, 4x1 desktop) -->
        <div class="row g-2 g-md-3 mb-3">
          <div class="col-6 col-md-3">
            <div class="geo-kpi-card" :class="{ 'is-active': $store.state.activeTab === 'countries' }" @click="setTab('countries')">
              <div class="geo-kpi-icon"><img :src="icon('flag', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="geo-kpi-value">[[ $store.state.stats.countries ]]</div>
                <div class="geo-kpi-label">[[ labels.kpiCountries ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="geo-kpi-card" :class="{ 'is-active': $store.state.activeTab === 'regions' }" @click="setTab('regions')">
              <div class="geo-kpi-icon"><img :src="icon('map', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="geo-kpi-value">[[ $store.state.stats.regions ]]</div>
                <div class="geo-kpi-label">[[ labels.kpiRegions ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="geo-kpi-card" :class="{ 'is-active': $store.state.activeTab === 'cities' }" @click="setTab('cities')">
              <div class="geo-kpi-icon"><img :src="icon('location_city', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="geo-kpi-value">[[ $store.state.stats.cities ]]</div>
                <div class="geo-kpi-label">[[ labels.kpiCities ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="geo-kpi-card" :class="{ 'is-active': $store.state.activeTab === 'zones' }" @click="setTab('zones')">
              <div class="geo-kpi-icon"><img :src="icon('travel_explore', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="geo-kpi-value">[[ $store.state.stats.zones ]]</div>
                <div class="geo-kpi-label">[[ labels.kpiZones ]]</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Barre d'onglets & Filtres en cascade -->
        <div class="ds-card p-3 mb-3">
          <div class="geo-tabs-scroll mb-3">
            <button type="button" class="ds-btn ds-btn-sm geo-tab-btn"
                    :class="$store.state.activeTab === 'countries' ? 'ds-btn-primary' : 'ds-btn-secondary'"
                    @click="setTab('countries')">[[ labels.tabCountries ]]</button>
            <button type="button" class="ds-btn ds-btn-sm geo-tab-btn"
                    :class="$store.state.activeTab === 'regions' ? 'ds-btn-primary' : 'ds-btn-secondary'"
                    @click="setTab('regions')">[[ labels.tabRegions ]]</button>
            <button type="button" class="ds-btn ds-btn-sm geo-tab-btn"
                    :class="$store.state.activeTab === 'cities' ? 'ds-btn-primary' : 'ds-btn-secondary'"
                    @click="setTab('cities')">[[ labels.tabCities ]]</button>
            <button type="button" class="ds-btn ds-btn-sm geo-tab-btn"
                    :class="$store.state.activeTab === 'zones' ? 'ds-btn-primary' : 'ds-btn-secondary'"
                    @click="setTab('zones')">[[ labels.tabZones ]]</button>
          </div>

          <div class="row g-2">
            <div class="col-12 col-md-5">
              <input type="search" class="ds-input w-100"
                     :value="$store.state.search"
                     :placeholder="labels.searchPlaceholder"
                     @input="onSearchInput($event.target.value)" />
            </div>
            <div v-if="$store.state.activeTab === 'regions' || $store.state.activeTab === 'cities'" class="col-12 col-md-4">
              <select class="ds-input w-100"
                      :value="$store.state.filterCountryId"
                      @change="onFilterCountryChange($event.target.value)">
                <option value="">[[ labels.allCountries ]]</option>
                <option v-for="c in $store.state.allCountries" :key="c.code_iso" :value="c.code_iso">
                  [[ c.name ]] ([[ c.code_iso ]])
                </option>
              </select>
            </div>
            <div v-if="$store.state.activeTab === 'cities'" class="col-12 col-md-3">
              <select class="ds-input w-100"
                      :value="$store.state.filterRegionId"
                      @change="onFilterRegionChange($event.target.value)">
                <option value="">[[ labels.allRegions ]]</option>
                <option v-for="r in $store.state.filterRegions" :key="r.id" :value="r.id">
                  [[ r.name ]]
                </option>
              </select>
            </div>
          </div>
        </div>

        <!-- Squelette pendant chargement -->
        <div v-if="$store.state.loading" class="ds-card p-3">
          <div class="ds-skeleton-line mb-2" style="height: 44px;"></div>
          <div class="ds-skeleton-line mb-2" style="height: 44px;"></div>
          <div class="ds-skeleton-line" style="height: 44px;"></div>
        </div>

        <!-- \xC9tat vide -->
        <div v-else-if="activeItems.length === 0" class="ds-card p-4 p-md-5 text-center">
          <img :src="icon('public')" alt="" width="40" height="40" class="mb-2 opacity-50">
          <h2 class="h6 fw-bold mb-1">[[ labels.emptyTitle ]]</h2>
          <p class="text-muted small mb-0">[[ labels.emptyDesc ]]</p>
        </div>

        <!-- Tableaux par onglet -->
        <div v-else class="ds-card p-0 overflow-hidden">
          <div class="table-responsive">
            <!-- PAYS -->
            <table v-if="$store.state.activeTab === 'countries'" class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colCode ]]</th>
                  <th>[[ labels.colName ]]</th>
                  <th class="d-none d-sm-table-cell">[[ labels.colPhone ]]</th>
                  <th class="d-none d-md-table-cell">[[ labels.colCurrency ]]</th>
                  <th>[[ labels.colStatus ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in $store.state.countries" :key="item.code_iso">
                  <td><span class="ds-badge ds-badge-neutral geo-code-chip">[[ item.code_iso ]]</span></td>
                  <td class="fw-semibold">[[ item.name ]]</td>
                  <td class="d-none d-sm-table-cell">[[ item.phone_code || '\u2014' ]]</td>
                  <td class="d-none d-md-table-cell">[[ item.default_currency_code || '\u2014' ]]</td>
                  <td>
                    <span class="ds-badge ds-badge-pill" :class="item.is_active ? 'ds-badge-success' : 'ds-badge-neutral'">
                      [[ item.is_active ? labels.statusActive : labels.statusInactive ]]
                    </span>
                  </td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditModal(item)">
                      <img :src="icon('edit')" alt="" width="16" height="16">
                    </button>
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete(item.code_iso)">
                      <img :src="icon('delete', '#dc2626')" alt="" width="16" height="16">
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>

            <!-- R\xC9GIONS -->
            <table v-else-if="$store.state.activeTab === 'regions'" class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colCode ]]</th>
                  <th>[[ labels.colName ]]</th>
                  <th>[[ labels.colCountry ]]</th>
                  <th>[[ labels.colStatus ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in $store.state.regions" :key="item.id">
                  <td><span class="ds-badge ds-badge-neutral geo-code-chip">[[ item.code || item.id ]]</span></td>
                  <td class="fw-semibold">[[ item.name ]]</td>
                  <td>[[ item.country_name || item.country_id ]]</td>
                  <td>
                    <span class="ds-badge ds-badge-pill" :class="item.is_active ? 'ds-badge-success' : 'ds-badge-neutral'">
                      [[ item.is_active ? labels.statusActive : labels.statusInactive ]]
                    </span>
                  </td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditModal(item)">
                      <img :src="icon('edit')" alt="" width="16" height="16">
                    </button>
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete(item.id)">
                      <img :src="icon('delete', '#dc2626')" alt="" width="16" height="16">
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>

            <!-- VILLES -->
            <table v-else-if="$store.state.activeTab === 'cities'" class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colName ]]</th>
                  <th>[[ labels.colRegion ]]</th>
                  <th class="d-none d-md-table-cell">[[ labels.colPostal ]]</th>
                  <th>[[ labels.colStatus ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in $store.state.cities" :key="item.id">
                  <td class="fw-semibold">[[ item.name ]]</td>
                  <td>[[ item.region_name || item.region_id ]]</td>
                  <td class="d-none d-md-table-cell">[[ item.postal_code || '\u2014' ]]</td>
                  <td>
                    <span class="ds-badge ds-badge-pill" :class="item.is_active ? 'ds-badge-success' : 'ds-badge-neutral'">
                      [[ item.is_active ? labels.statusActive : labels.statusInactive ]]
                    </span>
                  </td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditModal(item)">
                      <img :src="icon('edit')" alt="" width="16" height="16">
                    </button>
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete(item.id)">
                      <img :src="icon('delete', '#dc2626')" alt="" width="16" height="16">
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>

            <!-- ZONES -->
            <table v-else class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colCode ]]</th>
                  <th>[[ labels.colName ]]</th>
                  <th class="d-none d-md-table-cell">[[ labels.colCountries ]]</th>
                  <th>[[ labels.colStatus ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in $store.state.zones" :key="item.id">
                  <td><span class="ds-badge ds-badge-info geo-code-chip">[[ item.code ]]</span></td>
                  <td class="fw-semibold">[[ item.name ]]</td>
                  <td class="d-none d-md-table-cell">[[ (item.country_ids || []).join(', ') || '\u2014' ]]</td>
                  <td>
                    <span class="ds-badge ds-badge-pill" :class="item.is_active ? 'ds-badge-success' : 'ds-badge-neutral'">
                      [[ item.is_active ? labels.statusActive : labels.statusInactive ]]
                    </span>
                  </td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditModal(item)">
                      <img :src="icon('edit')" alt="" width="16" height="16">
                    </button>
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete(item.id)">
                      <img :src="icon('delete', '#dc2626')" alt="" width="16" height="16">
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Modale Cr\xE9ation / \xC9dition Mobile-First -->
        <div v-if="modalOpen" class="geo-modal-backdrop" @click.self="closeModal">
          <div class="geo-modal-dialog">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h2 class="h5 fw-bold mb-0">[[ modalTitle ]]</h2>
              <button type="button" class="ds-close-btn" @click="closeModal">\u2715</button>
            </div>

            <form @submit.prevent="submitForm">
              <!-- Formulaire PAYS -->
              <div v-if="$store.state.activeTab === 'countries'" class="row g-3">
                <div class="col-12 col-sm-6">
                  <label class="ds-label mb-1">[[ labels.fieldCodeIso ]] *</label>
                  <input type="text" class="ds-input w-100" v-model="form.code_iso" :disabled="Boolean(editingId)" maxlength="3" required />
                </div>
                <div class="col-12 col-sm-6">
                  <label class="ds-label mb-1">[[ labels.fieldCodeIso2 ]]</label>
                  <input type="text" class="ds-input w-100" v-model="form.code_iso2" maxlength="2" />
                </div>
                <div class="col-12">
                  <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                  <input type="text" class="ds-input w-100" v-model="form.name" required />
                </div>
                <div class="col-12 col-sm-6">
                  <label class="ds-label mb-1">[[ labels.fieldPhoneCode ]]</label>
                  <input type="text" class="ds-input w-100" v-model="form.phone_code" placeholder="+237" />
                </div>
                <div class="col-12 col-sm-6">
                  <label class="ds-label mb-1">[[ labels.fieldCurrency ]]</label>
                  <input type="text" class="ds-input w-100" v-model="form.default_currency_code" maxlength="3" placeholder="XAF" />
                </div>
              </div>

              <!-- Formulaire R\xC9GION -->
              <div v-else-if="$store.state.activeTab === 'regions'" class="row g-3">
                <div class="col-12">
                  <label class="ds-label mb-1">[[ labels.fieldCountry ]] *</label>
                  <select class="ds-input w-100" v-model="form.country_id" required>
                    <option value="">--</option>
                    <option v-for="c in $store.state.allCountries" :key="c.code_iso" :value="c.code_iso">
                      [[ c.name ]] ([[ c.code_iso ]])
                    </option>
                  </select>
                </div>
                <div class="col-12 col-sm-4">
                  <label class="ds-label mb-1">[[ labels.fieldCode ]]</label>
                  <input type="text" class="ds-input w-100" v-model="form.code" maxlength="32" />
                </div>
                <div class="col-12 col-sm-8">
                  <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                  <input type="text" class="ds-input w-100" v-model="form.name" required />
                </div>
              </div>

              <!-- Formulaire VILLE -->
              <div v-else-if="$store.state.activeTab === 'cities'" class="row g-3">
                <div class="col-12">
                  <label class="ds-label mb-1">[[ labels.fieldRegion ]] *</label>
                  <select class="ds-input w-100" v-model="form.region_id" required>
                    <option value="">--</option>
                    <option v-for="r in $store.state.filterRegions" :key="r.id" :value="r.id">
                      [[ r.name ]] ([[ r.country_id ]])
                    </option>
                  </select>
                </div>
                <div class="col-12 col-sm-8">
                  <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                  <input type="text" class="ds-input w-100" v-model="form.name" required />
                </div>
                <div class="col-12 col-sm-4">
                  <label class="ds-label mb-1">[[ labels.fieldPostalCode ]]</label>
                  <input type="text" class="ds-input w-100" v-model="form.postal_code" maxlength="20" />
                </div>
              </div>

              <!-- Formulaire ZONE -->
              <div v-else class="row g-3">
                <div class="col-12 col-sm-4">
                  <label class="ds-label mb-1">[[ labels.fieldCode ]]</label>
                  <input type="text" class="ds-input w-100" v-model="form.code" maxlength="50" />
                </div>
                <div class="col-12 col-sm-8">
                  <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                  <input type="text" class="ds-input w-100" v-model="form.name" required />
                </div>
                <div class="col-12">
                  <label class="ds-label mb-1">[[ labels.fieldDescription ]]</label>
                  <textarea class="ds-input w-100" rows="2" v-model="form.description"></textarea>
                </div>
                <div class="col-12">
                  <label class="ds-label mb-1">[[ labels.fieldZoneCountries ]]</label>
                  <input type="text" class="ds-input w-100" v-model="form.country_ids_text" placeholder="CMR, GAB, COG" />
                </div>
              </div>

              <div class="mt-3 d-flex align-items-center gap-2">
                <input type="checkbox" id="geo-is-active" v-model="form.is_active" />
                <label for="geo-is-active" class="mb-0 small">[[ labels.fieldActive ]]</label>
              </div>

              <div class="d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-4">
                <button type="button" class="ds-btn ds-btn-secondary" @click="closeModal">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>
          </div>
        </div>
      </div>
    `,methods:{icon(t,e){return u(t,e)},setTab(t){this.$store.commit("SET_TAB",t),this.$router.push("/"+t),t==="cities"&&this.$store.dispatch("fetchRegionOptions",this.$store.state.filterCountryId),this.$store.dispatch("fetchCurrentTab")},onSearchInput(t){this.$store.commit("SET_SEARCH",t),l&&clearTimeout(l),l=setTimeout(()=>{this.$store.dispatch("fetchCurrentTab")},250)},onFilterCountryChange(t){this.$store.commit("SET_FILTER_COUNTRY",t),this.$store.state.activeTab==="cities"&&this.$store.dispatch("fetchRegionOptions",t),this.$store.dispatch("fetchCurrentTab")},onFilterRegionChange(t){this.$store.commit("SET_FILTER_REGION",t),this.$store.dispatch("fetchCurrentTab")},openCreateModal(){this.editingId=null,this.form={code_iso:"",code_iso2:"",name:"",phone_code:"",default_currency_code:"XAF",country_id:this.$store.state.filterCountryId||"",region_id:this.$store.state.filterRegionId||"",code:"",postal_code:"",description:"",country_ids_text:"",is_active:!0},this.$store.state.activeTab==="cities"&&this.$store.state.filterRegions.length===0&&this.$store.dispatch("fetchRegionOptions",this.$store.state.filterCountryId),this.modalOpen=!0},openEditModal(t){const e=this.$store.state.activeTab;this.editingId=e==="countries"?t.code_iso:t.id,this.form={code_iso:t.code_iso||"",code_iso2:t.code_iso2||"",name:t.name||"",phone_code:t.phone_code||"",default_currency_code:t.default_currency_code||"",country_id:t.country_id||"",region_id:t.region_id||"",code:t.code||"",postal_code:t.postal_code||"",description:t.description||"",country_ids_text:Array.isArray(t.country_ids)?t.country_ids.join(", "):"",is_active:t.is_active!==!1},e==="cities"&&this.$store.state.filterRegions.length===0&&this.$store.dispatch("fetchRegionOptions",""),this.modalOpen=!0},closeModal(){this.modalOpen=!1},async submitForm(){const t=this.$store.state.activeTab;let e={is_active:this.form.is_active};if(t==="countries")e={...e,code_iso:this.form.code_iso,code_iso2:this.form.code_iso2||null,name:this.form.name,phone_code:this.form.phone_code||null,default_currency_code:this.form.default_currency_code||null};else if(t==="regions")e={...e,country_id:this.form.country_id,code:this.form.code||null,name:this.form.name};else if(t==="cities")e={...e,region_id:this.form.region_id,name:this.form.name,postal_code:this.form.postal_code||null};else{const n=(this.form.country_ids_text||"").split(",").map(r=>r.trim().toUpperCase()).filter(Boolean);e={...e,code:this.form.code||null,name:this.form.name,description:this.form.description||null,country_ids:n}}await this.$store.dispatch("saveEntity",{type:t,id:this.editingId,payload:e,successMessage:this.labels.savedSuccess})&&this.closeModal()},async onDelete(t){window.confirm(this.labels.deleteConfirm||"Confirmer la suppression ?")&&await this.$store.dispatch("deleteEntity",{type:this.$store.state.activeTab,id:t,successMessage:this.labels.deletedSuccess})},async onSeed(){window.confirm(this.labels.seedConfirm||"Initialiser les donn\xE9es ?")&&await this.$store.dispatch("seedDefaults",this.labels.seedSuccess)}},mounted(){const t=(window.location.hash||"").replace(/^#\/?/,"").split("?")[0];["countries","regions","cities","zones"].includes(t)&&this.$store.commit("SET_TAB",t),this.$store.dispatch("fetchCountryOptions"),this.$store.dispatch("fetchCurrentTab"),window.addEventListener("hashchange",()=>{const e=(window.location.hash||"").replace(/^#\/?/,"").split("?")[0];["countries","regions","cities","zones"].includes(e)&&e!==this.$store.state.activeTab&&(this.$store.commit("SET_TAB",e),e==="cities"&&this.$store.dispatch("fetchRegionOptions",this.$store.state.filterCountryId),this.$store.dispatch("fetchCurrentTab"))})}});a.use(o),a.use(d),a.mount("#melodi-geo-app")}document.readyState==="loading"?document.addEventListener("DOMContentLoaded",c):c();
//# sourceMappingURL=app.js.map
