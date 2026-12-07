// @ts-nocheck
import { MelodiRouter } from '/static/base/melodiJS/index.js';

const EmptyView = { template: '<div></div>' };

export const router = new MelodiRouter({
  mode: 'hash',
  routes: [
    { path: '/', name: 'geo-root', component: EmptyView },
    { path: '/countries', name: 'geo-countries', component: EmptyView },
    { path: '/regions', name: 'geo-regions', component: EmptyView },
    { path: '/cities', name: 'geo-cities', component: EmptyView },
    { path: '/zones', name: 'geo-zones', component: EmptyView },
    { path: '*', name: 'geo-fallback', component: EmptyView },
  ],
});
