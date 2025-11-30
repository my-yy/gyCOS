<template>
  <div class="database-info">
    <div class="header">
      <h2>数据库信息</h2>
      <router-link to="/" class="back-link">← 返回项目列表</router-link>
    </div>
    
    <div class="stats-section">
      <h3>数据库统计</h3>
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-title">HDD文件映射</div>
          <div class="stat-value">{{ hddFilesCount.toLocaleString() }}</div>
          <div class="stat-desc">条记录</div>
        </div>
        <div class="stat-card">
          <div class="stat-title">FastMD5缓存</div>
          <div class="stat-value">{{ fastMd5Count.toLocaleString() }}</div>
          <div class="stat-desc">条记录</div>
        </div>
      </div>
    </div>
    
    <div class="backup-section">
      <h3>一键备份</h3>
      <div class="backup-controls">
        <button 
          @click="startBackup" 
          :disabled="backupInProgress"
          class="backup-btn"
          :class="{ 'loading': backupInProgress }"
        >
          {{ backupInProgress ? '备份中...' : '开始备份' }}
        </button>
        
        <div v-if="backupInProgress" class="backup-progress">
          <div class="spinner"></div>
          <span>正在备份数据库和文件列表，请稍候...</span>
        </div>
      </div>
      
      <div v-if="backupResult" class="backup-result">
        <h4>备份结果</h4>
        <div class="result-grid">
          <div class="result-item">
            <span class="label">备份目录:</span>
            <span class="value">{{ backupResult.backup_dir }}</span>
          </div>
          <div class="result-item">
            <span class="label">数据库备份:</span>
            <span class="value" :class="{ 'success': backupResult.db_dump_success, 'error': !backupResult.db_dump_success }">
              {{ backupResult.db_dump_success ? '成功' : '失败' }}
            </span>
          </div>
          <div class="result-item" v-if="backupResult.db_dump_path">
            <span class="label">数据库备份路径:</span>
            <span class="value">{{ backupResult.db_dump_path }}</span>
          </div>
          <div class="result-item">
            <span class="label">文件列表备份:</span>
            <span class="value" :class="{ 'success': backupResult.filelist_success, 'error': !backupResult.filelist_success }">
              {{ backupResult.filelist_success ? '成功' : '失败' }}
            </span>
          </div>
          <div class="result-item" v-if="backupResult.filelist_path">
            <span class="label">文件列表备份路径:</span>
            <span class="value">{{ backupResult.filelist_path }}</span>
          </div>
          <div v-if="backupResult.error" class="result-item error">
            <span class="label">错误信息:</span>
            <span class="value">{{ backupResult.error }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import http from '../utils/web_util'

export default {
  name: 'DatabaseInfo',
  data() {
    return {
      hddFilesCount: 0,
      fastMd5Count: 0,
      backupInProgress: false,
      backupResult: null,
      loading: true
    }
  },
  async mounted() {
    await this.loadStats()
  },
  methods: {
    async loadStats() {
      try {
        this.loading = true
        const response = await http.getHttp().get('/db/stats')
        if (response.data.status === 'ok') {
          this.hddFilesCount = response.data.hdd_files_count
          this.fastMd5Count = response.data.fast_md5_count
        }
      } catch (error) {
        console.error('获取数据库统计失败:', error)
        alert('获取数据库统计失败: ' + (error.response?.data?.error || error.message))
      } finally {
        this.loading = false
      }
    },
    
    async startBackup() {
      try {
        this.backupInProgress = true
        this.backupResult = null
        
        const response = await http.getHttp().post('/db/backup')
        this.backupResult = response.data
        
        // 显示结果通知
        if (response.data.db_dump_success && response.data.filelist_success) {
          alert('备份成功完成！')
        } else {
          alert('备份完成，但部分操作可能失败，请查看详细信息。')
        }
        
      } catch (error) {
        console.error('备份失败:', error)
        const errorMsg = error.response?.data?.error || error.message
        this.backupResult = {
          backup_dir: '',
          db_dump_success: false,
          filelist_success: false,
          error: errorMsg
        }
        alert('备份失败: ' + errorMsg)
      } finally {
        this.backupInProgress = false
      }
    }
  }
}
</script>

<style scoped>
.database-info {
  padding: 20px;
  min-width: 800px;
  max-width: 1200px;
  margin: 0 auto;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  padding-bottom: 15px;
  border-bottom: 1px solid #eee;
}

.header h2 {
  margin: 0;
  color: #2c3e50;
}

.back-link {
  color: #42b983;
  text-decoration: none;
  font-weight: bold;
  padding: 8px 16px;
  border: 1px solid #42b983;
  border-radius: 4px;
  transition: all 0.3s;
}

.back-link:hover {
  background-color: #42b983;
  color: white;
}

.stats-section, .backup-section {
  margin-bottom: 40px;
}

.stats-section h3, .backup-section h3 {
  margin-bottom: 20px;
  color: #2c3e50;
  font-size: 1.3em;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

.stat-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 25px;
  border-radius: 12px;
  text-align: center;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
  transition: transform 0.3s, box-shadow 0.3s;
}

.stat-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
}

.stat-title {
  font-size: 0.9em;
  opacity: 0.9;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 2.5em;
  font-weight: bold;
  margin-bottom: 5px;
}

.stat-desc {
  font-size: 0.8em;
  opacity: 0.8;
}

.backup-controls {
  margin-bottom: 30px;
}

.backup-btn {
  background: linear-gradient(135deg, #42b983 0%, #3aa876 100%);
  color: white;
  border: none;
  padding: 12px 30px;
  border-radius: 6px;
  font-size: 1em;
  font-weight: bold;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 2px 10px rgba(66, 185, 131, 0.3);
}

.backup-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 20px rgba(66, 185, 131, 0.4);
}

.backup-btn:disabled {
  background: #ccc;
  cursor: not-allowed;
  box-shadow: none;
}

.backup-btn.loading {
  background: linear-gradient(135deg, #f39c12 0%, #e67e22 100%);
}

.backup-progress {
  display: flex;
  align-items: center;
  margin-top: 15px;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 6px;
  color: #666;
}

.spinner {
  width: 20px;
  height: 20px;
  border: 2px solid #ddd;
  border-top: 2px solid #42b983;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-right: 10px;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.backup-result {
  background: #f8f9fa;
  border: 1px solid #dee2e6;
  border-radius: 8px;
  padding: 20px;
}

.backup-result h4 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #2c3e50;
}

.result-grid {
  display: grid;
  gap: 10px;
}

.result-item {
  display: flex;
  padding: 8px 0;
  border-bottom: 1px solid #eee;
}

.result-item:last-child {
  border-bottom: none;
}

.result-item .label {
  font-weight: bold;
  min-width: 150px;
  color: #555;
}

.result-item .value {
  flex: 1;
  word-break: break-all;
}

.result-item .value.success {
  color: #28a745;
  font-weight: bold;
}

.result-item .value.error {
  color: #dc3545;
  font-weight: bold;
}

.result-item.error {
  background: #f8d7da;
  padding: 10px;
  border-radius: 4px;
  border-left: 4px solid #dc3545;
}

@media (max-width: 768px) {
  .database-info {
    padding: 15px;
  }
  
  .header {
    flex-direction: column;
    gap: 15px;
    text-align: center;
  }
  
  .stats-grid {
    grid-template-columns: 1fr;
  }
  
  .result-item {
    flex-direction: column;
    gap: 5px;
  }
  
  .result-item .label {
    min-width: auto;
  }
}
</style>