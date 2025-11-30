<template>
  <div class="project-list">
    <el-card>
<!--      <div slot="header">-->
<!--        <span>已备份项目列表</span>-->
<!--      </div>-->
      <el-table :data="projects" style="width: 100%" v-loading="loading">
        <el-table-column prop="name" label="项目名称">
          <template slot-scope="scope">
            <el-link
                type="primary"
                @click="goToProject(scope.row.name)"
                style="font-size: 16px; font-weight: bold;"
            >
              {{ scope.row.name }}
            </el-link>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="projects.length === 0 && !loading" class="empty-state">
        <el-empty description="暂无备份项目"></el-empty>
      </div>
    </el-card>
  </div>
</template>

<script>
import web_util from "@/utils/web_util";

export default {
  name: 'ProjectList',
  data() {
    return {
      projects: [],
      loading: false
    }
  },
  methods: {
    async loadProjects() {
      this.loading = true
      try {
        const response = await web_util.getHttp().get('/get_projects')
        this.projects = response.data.projects || []
      } catch (error) {
        this.$message.error('加载项目列表失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },
    goToProject(projectName) {
      this.$router.push(`/project/${projectName}`)
    }
  },
  mounted() {
    this.loadProjects()
  }
}
</script>

<style scoped>
.project-list {
  max-width: 1200px;
  margin: 0 auto;
}

.empty-state {
  text-align: center;
  padding: 40px 0;
}
</style>