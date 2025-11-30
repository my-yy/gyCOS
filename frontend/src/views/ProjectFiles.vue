<template>
  <div class="project-files">
    <el-card>
      <div slot="header">
        <el-button @click="goBack" type="text" icon="el-icon-arrow-left">
          返回项目列表
        </el-button>
        <span style="margin-left: 20px;">项目: {{ projectName }}</span>
      </div>

      <el-table :data="files" style="width: 100%" v-loading="loading">
        <el-table-column prop="name" label="备份文件" min-width="150">
          <template slot-scope="scope">
            <el-link
                type="primary"
                @click="goToFile(scope.row.name)"
                style="font-weight: bold;"
            >
              {{ scope.row.name }}
            </el-link>
<!--            <div v-if="scope.row.source_path" class="source-path">-->
<!--              {{ scope.row.source_path }}-->
<!--            </div>-->
          </template>
        </el-table-column>
        
        <el-table-column prop="backup_time" label="备份时间" width="200">
          <template slot-scope="scope">
            <span v-if="scope.row.backup_time">{{ formatBackupTime(scope.row.backup_time) }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="total_files" label="文件数" width="80" align="right">
          <template slot-scope="scope">
            <span v-if="scope.row.has_summary">{{ scope.row.total_files.toLocaleString() }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="total_size_formatted" label="总大小" width="100" align="right">
          <template slot-scope="scope">
            <span v-if="scope.row.has_summary">{{ scope.row.total_size_formatted }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="new_files" label="新增" width="70" align="right">
          <template slot-scope="scope">
            <el-tag v-if="scope.row.has_summary" type="success" size="mini">
              {{ scope.row.new_files.toLocaleString() }}
            </el-tag>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="duplicate_files" label="重复" width="70" align="right">
          <template slot-scope="scope">
            <el-tag v-if="scope.row.has_summary" type="info" size="mini">
              {{ scope.row.duplicate_files.toLocaleString() }}
            </el-tag>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="error_count" label="错误" width="60" align="right">
          <template slot-scope="scope">
            <el-tag v-if="scope.row.has_summary && scope.row.error_count > 0" type="danger" size="mini">
              {{ scope.row.error_count }}
            </el-tag>
            <el-tag v-else-if="scope.row.has_summary && scope.row.error_count === 0" type="success" size="mini">
              0
            </el-tag>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="duration_formatted" label="耗时" width="120" align="right">
          <template slot-scope="scope">
            <span v-if="scope.row.has_summary">{{ scope.row.duration_formatted }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="size" label="列表文件大小" width="140" align="right">
          <template slot-scope="scope">
            {{ formatSize(scope.row.size) }}
          </template>
        </el-table-column>
        
<!--        <el-table-column prop="mtime" label="修改时间" width="160">-->
<!--          <template slot-scope="scope">-->
<!--            {{ formatDate(scope.row.mtime) }}-->
<!--          </template>-->
<!--        </el-table-column>-->
      </el-table>

      <div v-if="files.length === 0 && !loading" class="empty-state">
        <el-empty description="暂无备份文件"></el-empty>
      </div>

      <!-- 分页组件 -->
      <div v-if="pagination.total_pages > 1" class="pagination-container">
        <el-pagination
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
          :current-page="pagination.current_page"
          :page-sizes="[10, 20, 50, 100]"
          :page-size="pagination.page_size"
          layout="total, sizes, prev, pager, next, jumper"
          :total="pagination.total_files">
        </el-pagination>
      </div>
    </el-card>
  </div>
</template>

<script>
import web_util from "@/utils/web_util";

export default {
  name: 'ProjectFiles',
  data() {
    return {
      projectName: '',
      files: [],
      loading: false,
      pagination: {
        current_page: 1,
        page_size: 20,
        total_files: 0,
        total_pages: 0,
        has_next: false,
        has_prev: false
      }
    }
  },
  methods: {
    async loadFiles() {
      this.loading = true
      try {
        const response = await web_util.getHttp().get(`/project/${this.projectName}`, {
          params: {
            page: this.pagination.current_page,
            page_size: this.pagination.page_size
          }
        })
        this.files = response.data.files || []
        this.pagination = response.data.pagination || this.pagination
      } catch (error) {
        this.$message.error('加载文件列表失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },
    handleSizeChange(newSize) {
      this.pagination.page_size = newSize
      this.pagination.current_page = 1
      this.loadFiles()
    },
    handleCurrentChange(newPage) {
      this.pagination.current_page = newPage
      this.loadFiles()
    },
    goToFile(filename) {
      this.$router.push(`/project/${this.projectName}/${filename}`)
    },
    goBack() {
      this.$router.push('/')
    },
    formatSize(bytes) {
      for (let unit of ['B', 'KB', 'MB', 'GB']) {
        if (bytes < 1024.0) {
          return bytes.toFixed(1) + ' ' + unit
        }
        bytes /= 1024.0
      }
      return bytes.toFixed(1) + ' TB'
    },
    formatDate(timestamp) {
      return new Date(timestamp * 1000).toLocaleString()
    },
    formatBackupTime(backupTime) {
      // 将 "2025-11-30_12-09-28" 格式转换为 "2025-11-30 12:09:28" 格式
      if (!backupTime) return ''
      return backupTime.replace('_', ' ').replace(/(\d{2})-(\d{2})-(\d{2})$/, '$1:$2:$3')
    }
  },
  mounted() {
    this.projectName = this.$route.params.projectName
    this.loadFiles()
  },
  watch: {
    '$route'(to, from) {
      if (to.params.projectName !== this.projectName) {
        this.projectName = to.params.projectName
        this.loadFiles()
      }
    }
  }
}
</script>

<style scoped>
.project-files {
  max-width: 1600px;
  margin: 0 auto;
}

.source-path {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  word-break: break-all;
}

.text-muted {
  color: #c0c4cc;
}

.empty-state {
  text-align: center;
  padding: 40px 0;
}

.pagination-container {
  margin-top: 20px;
  text-align: center;
}
</style>