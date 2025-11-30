import Vue from 'vue'
import VueRouter from 'vue-router'
import HomeView from '../views/HomeView.vue'
import ProjectList from '../views/ProjectList.vue'
import ProjectFiles from '../views/ProjectFiles.vue'
import FileContent from '../views/FileContent.vue'
import DatabaseInfo from '../views/DatabaseInfo.vue'

Vue.use(VueRouter)

const routes = [
    {
        path: '/',
        component: HomeView,
        children: [
            {
                path: '',
                component: ProjectList
            },
            {
                path: 'project/:projectName',
                component: ProjectFiles,
                name: 'ProjectFiles'
            },
            {
                path: 'project/:projectName/:filename',
                component: FileContent,
                name: 'FileContent'
            }
        ]
    },
    {
        path: '/db',
        component: DatabaseInfo,
        name: 'DatabaseInfo'
    }
]

const router = new VueRouter({
    mode: 'history',
    routes
})

export default router
