<template>
  <div class="file-content">
    <el-card>
      <div slot="header">
        <el-button @click="goBack" type="text" icon="el-icon-arrow-left">
          返回文件列表
        </el-button>
        <span style="margin-left: 20px;">{{ projectName }} / {{ filename }}</span>
      </div>

      <el-table :data="files" style="width: 100%" v-loading="loading" max-height="600">
        <el-table-column type="index" label="#" width="60"></el-table-column>
        <el-table-column prop="filename" label="文件名">
          <template slot-scope="scope">
            <el-link
                type="primary"
                @click="downloadFile(scope.row.md5, scope.row.filename)"
                style="text-decoration: underline;"
            >
              {{ scope.row.filepath }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="size_formatted" label="大小" width="100"></el-table-column>
        <el-table-column prop="mtime_formatted" label="修改时间" width="160"></el-table-column>
        <el-table-column prop="md5" label="MD5" width="100" show-overflow-tooltip></el-table-column>
        <el-table-column prop="inode" label="Inode" width="100"></el-table-column>
      </el-table>

      <div v-if="files.length === 0 && !loading" class="empty-state">
        <el-empty description="文件内容为空"></el-empty>
      </div>

      <!-- 分页组件 -->
      <div v-if="pagination.total_pages > 1" class="pagination-container">
        <el-pagination
            @size-change="handleSizeChange"
            @current-change="handleCurrentChange"
            :current-page="pagination.current_page"
            :page-sizes="[20, 50, 100, 200]"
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
  name: 'FileContent',
  data() {
    return {
      projectName: '',
      filename: '',
      files: [],
      loading: false,
      pagination: {
        current_page: 1,
        page_size: 50,
        total_files: 0,
        total_pages: 0,
        has_next: false,
        has_prev: false
      }
    }
  },
  methods: {
    async loadFileContent() {
      this.loading = true
      try {
        const response = await web_util.getHttp().get(`/project/${this.projectName}/${this.filename}`, {
          params: {
            page: this.pagination.current_page,
            page_size: this.pagination.page_size
          }
        })
        this.files = response.data.files || []
        this.pagination = response.data.pagination || this.pagination
      } catch (error) {
        this.$message.error('加载文件内容失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },
    handleSizeChange(newSize) {
      this.pagination.page_size = newSize
      this.pagination.current_page = 1
      this.loadFileContent()
    },
    handleCurrentChange(newPage) {
      this.pagination.current_page = newPage
      this.loadFileContent()
    },
    async downloadFile(md5, filename) {
      // 立即显示下载开始消息
      this.$message.success('文件下载：' + filename)

      try {
        // 使用完整的URL进行下载
        const downloadUrl = `${web_util.root_url}download/${md5}`

        // 创建一个隐藏的iframe来处理下载，这样可以显示浏览器下载进度
        const iframe = document.createElement('iframe')
        iframe.style.display = 'none'
        iframe.src = downloadUrl
        document.body.appendChild(iframe)

        // 监听iframe加载完成（对于文件下载，这通常意味着下载开始）
        iframe.onload = () => {
          setTimeout(() => {
            document.body.removeChild(iframe)
            // this.$message.success('文件下载已开始')
          }, 1000)
        }

        // 备用清理机制，防止iframe残留
        setTimeout(() => {
          if (iframe.parentNode) {
            document.body.removeChild(iframe)
          }
        }, 5000)

      } catch (error) {
        this.$message.error('下载文件失败: ' + error.message)
      }
    },
    goBack() {
      this.$router.push(`/project/${this.projectName}`)
    }
  },
  mounted() {
    this.projectName = this.$route.params.projectName
    this.filename = this.$route.params.filename
    this.loadFileContent()
  },
  watch: {
    '$route'(to, from) {
      if (to.params.projectName !== this.projectName || to.params.filename !== this.filename) {
        this.projectName = to.params.projectName
        this.filename = to.params.filename
        this.loadFileContent()
      }
    }
  }
}
</script>

<style scoped>
.file-content {
  max-width: 1400px;
  margin: 0 auto;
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