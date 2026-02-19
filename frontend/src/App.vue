<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

// --- Configuration ---
axios.defaults.baseURL = 'http://127.0.0.1:8000'

// --- State ---
const token = ref(localStorage.getItem('token') || '')
const isLoading = ref(false)
const username = ref('')
const password = ref('')
const search = ref('')
const diagnoses = ref([])
const patientName = ref('')
const selectedDiagnosis = ref(null)
const note = ref('')
const consultations = ref([])
const editingId = ref(null)
// --- Methods ---

// 1. JWT Login
const login = async () => {
  if (isLoading.value) return
  
  isLoading.value = true
  try {
    const res = await axios.post('/login', { 
      username: username.value, 
      password: password.value 
    })
    
    token.value = res.data.access_token
    localStorage.setItem('token', token.value)
    axios.defaults.headers.common['Authorization'] = `Bearer ${token.value}`
    
    // --- RESET THE LOGIN FORM HERE ---
    username.value = ''
    password.value = ''
    // ---------------------------------
    
    alert("Welcome back!")
    loadConsultations()
  } catch (e) {
    alert("Login failed. Check your username/password.")
  } finally {
    isLoading.value = false
  }
}

// 2. Search Diagnosis (from diagnoses.json)
const handleSearch = async () => {
  if (search.value.length < 2) {
    diagnoses.value = []
    return
  }
  try {
    const res = await axios.get(`/diagnosis?search=${search.value}`)
    diagnoses.value = res.data
  } catch (e) {
    console.error("Search error", e)
  }
}

// 3. Save Consultation
const saveConsultation = async () => {
  if (!selectedDiagnosis.value || !patientName.value) {
    alert("Please enter patient name and select a diagnosis.")
    return
  }

  const payload = {
    patient_name: patientName.value,
    diagnosis_code: selectedDiagnosis.value.code,
    note: note.value
  }

  try {
    if (editingId.value) {
      // IF EDITING: Use PUT and include the ID
      await axios.put(`/consultation/${editingId.value}`, payload)
      alert("Consultation Updated!")
    } else {
      // IF NEW: Use POST
      await axios.post('/consultation', payload)
      alert("Consultation Saved!")
    }

    // RESET EVERYTHING
    editingId.value = null // Clear the edit mode
    patientName.value = ''
    note.value = ''
    selectedDiagnosis.value = null
    search.value = ''
    diagnoses.value = []
    
    await loadConsultations()
  } catch (e) {
    alert("Operation failed.")
  }
}
// --- 4. Delete Record ---
const deleteConsultation = async (id) => {
  if (!confirm("Are you sure you want to delete this record?")) return
  try {
    await axios.delete(`/consultation/${id}`)
    loadConsultations()
  } catch (e) {
    alert("Delete failed")
  }
}

// --- 5. Edit Record ---
const editConsultation = (c) => {
  editingId.value = c.id
  patientName.value = c.patient_name
  note.value = c.note
  selectedDiagnosis.value = { code: c.diagnosis_code, description: "Editing..." }
  window.scrollTo(0, 0)
}


// 4. Load History
const loadConsultations = async () => {
  try {
    const res = await axios.get('/consultation')
    consultations.value = res.data
  } catch (e) {
    console.log("Error loading history:", e)
  }
}

const logout = () => {
  token.value = ''
  localStorage.removeItem('token')
  delete axios.defaults.headers.common['Authorization']
}

// Run on start
onMounted(() => {
  if (token.value) {
    axios.defaults.headers.common['Authorization'] = `Bearer ${token.value}`
    loadConsultations()
  }
})
</script>

<template>
  <div class="main-app">
    <div v-if="!token" class="login-card">
      <h1>🩺 Medical Portal</h1>
      <input v-model="username" placeholder="Username" />
      <input v-model="password" type="password" placeholder="Password" @keyup.enter="login" />
      <button @click="login" :disabled="isLoading">{{ isLoading ? 'Signing In...' : 'Sign In' }}</button>
    </div>

    <div v-else class="dashboard">
      <nav>
        <h2>Medical Dashboard</h2>
        <button @click="logout" class="logout-btn">Logout</button>
      </nav>

      <div class="grid">
        <div class="form-section">
          <div class="card">
            <h3>1. Search Diagnosis</h3>
            <input v-model="search" @input="handleSearch" placeholder="Type to search (e.g. A21)..." />
            <ul v-if="diagnoses.length" class="search-results">
              <li v-for="d in diagnoses" :key="d.code" @click="selectedDiagnosis = d">
                <strong>{{ d.code }}</strong> - {{ d.description }}
              </li>
            </ul>
          </div>

          <div class="card" v-if="selectedDiagnosis">
            <h3>2. Record Consultation</h3>
            <p>Selected: <strong>{{ selectedDiagnosis.code }}</strong></p>
            <input v-model="patientName" placeholder="Patient Name" />
            <textarea v-model="note" placeholder="Notes..."></textarea>
            <button @click="saveConsultation" class="save-btn">
              {{ editingId ? 'Update' : 'Save' }}
            </button>

            <button v-if="editingId" @click="editingId = null; patientName = ''; selectedDiagnosis = null" class="cancel-btn">
              Cancel Edit
            </button>
          </div>
        </div>

        <div class="history-section">
          <div class="card">
            <h3>3. Consultation History</h3>
            <div v-for="c in consultations" :key="c.id" class="history-item">
              <div class="history-header">
                <strong>{{ c.patient_name }}</strong>
                <span class="code-badge">{{ c.diagnosis_code }}</span>
              </div>
              <p>{{ c.note }}</p>
              
              <div class="actions">
                <button @click="editConsultation(c)" class="edit-btn">Edit</button>
                <button @click="deleteConsultation(c.id)" class="del-btn">Delete</button>
              </div>
            </div>
            <p v-if="!consultations.length">No records in database.</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>