import Vue from 'vue'
import App from './App.vue'
import router from './router'
import store from './store'
import axios from 'axios'

import ElementUI from 'element-ui';
import 'element-ui/lib/theme-chalk/index.css';
Vue.use(ElementUI);
Vue.prototype.$axios = axios

Vue.config.productionTip = false

// import $ from 'jquery';
// window.$ = window.jQuery = $;
// import 'justified-gallery'

// 在 Vue 应用中注册自定义指令
Vue.directive('lazy', {
  bind(el, binding) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          el.src = binding.value;
          observer.unobserve(el);
        }
      });
    });
    observer.observe(el);
  }
});


new Vue({
  router,
  store,
  render: h => h(App)
}).$mount('#app')
