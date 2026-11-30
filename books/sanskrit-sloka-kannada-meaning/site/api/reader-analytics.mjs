import {collect} from '../lib/analytics-collection.mjs';

export default {fetch: (request) => collect(request)};
