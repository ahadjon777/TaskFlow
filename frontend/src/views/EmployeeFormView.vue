<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";

const props = defineProps({ id: { type: String, default: null } });
const router = useRouter();
const isEdit = computed(() => Boolean(props.id));

const departments = ref([]);
const positions = ref([]);
const managers = ref([]);
const form = reactive({
  username: "", full_name: "", department: "", position: "", manager: "",
  is_active: true, password: "", role: "employee",
});
const error = ref("");
const saving = ref(false);
const loaded = ref(false);

function toBody() {
  const body = {
    username: form.username.trim(),
    role: form.role,
    full_name: form.full_name.trim(),
    department: form.department || null,
    position: form.position || null,
    manager: form.manager || null,
  };
  if (isEdit.value) body.is_active = form.is_active;
  if (form.password) body.password = form.password;
  return body;
}

async function submit() {
  error.value = "";
  saving.value = true;
  try {
    if (isEdit.value) {
      await api(`/admin/employees/${props.id}/`, { method: "PATCH", body: toBody() });
    } else {
      await api("/admin/employees/", { method: "POST", body: toBody() });
    }
    router.push("/xodimlar");
  } catch (e) {
    error.value = e.message;
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  try {
    const [d, p, m] = await Promise.all([
      api("/admin/departments/"),
      api("/admin/positions/"),
      api("/employees/", { query: { page_size: 200 } }),
    ]);
    departments.value = d;
    positions.value = p;
    managers.value = m.results;
    if (isEdit.value) {
      const e = await api(`/admin/employees/${props.id}/`);
      Object.assign(form, {
        username: e.username,
        full_name: e.full_name,
        department: e.department ?? "",
        position: e.position ?? "",
        manager: e.manager ?? "",
        is_active: e.is_active,
        role: e.role,
      });
    }
  } catch (e) {
    error.value = e.message;
  } finally {
    loaded.value = true;
  }
});
</script>

<template>
  <div class="page-head">
    <div>
      <h1>{{ isEdit ? "Xodimni tahrirlash" : "Yangi xodim" }}</h1>
      <p v-if="!isEdit">Login va boshlang‘ich parolni bering. Xodim keyin parolni o‘zgartirishi mumkin.</p>
      <p v-else>Lavozim yoki rahbar o‘zgarsa, topshiriq huquqlari shunga qarab yangilanadi.</p>
    </div>
    <div class="actions">
      <router-link to="/xodimlar">Ro‘yxatga qaytish</router-link>
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>

  <div class="card" v-if="loaded">
    <form @submit.prevent="submit">
      <div class="row">
        <div class="field">
          <label for="fn">To‘liq ism *</label>
          <input id="fn" v-model="form.full_name" required maxlength="200" />
        </div>
        <div class="field">
          <label for="un">Login *</label>
          <input id="un" v-model="form.username" required maxlength="150" autocomplete="off" />
        </div>
      </div>

      <div class="row">
        <div class="field">
          <label for="pos">Lavozim</label>
          <select id="pos" v-model="form.position">
            <option value="">Tanlanmagan</option>
            <option v-for="p in positions" :key="p.id" :value="p.id">{{ p.name }} (daraja {{ p.level }})</option>
          </select>
        </div>
        <div class="field">
          <label for="dep">Bo‘lim</label>
          <select id="dep" v-model="form.department">
            <option value="">Tanlanmagan</option>
            <option v-for="d in departments" :key="d.id" :value="d.id">{{ d.name }}</option>
          </select>
        </div>
      </div>

      <div class="field">
        <label for="mgr">Bevosita rahbar</label>
        <select id="mgr" v-model="form.manager">
          <option value="">Rahbari yo‘q</option>
          <option
            v-for="m in managers"
            :key="m.id"
            :value="m.id"
            :disabled="isEdit && String(m.id) === props.id"
          >{{ m.display_name }}<template v-if="m.position"> — {{ m.position }}</template></option>
        </select>
      </div>

      <div class="field">
        <label for="pw">{{ isEdit ? "Yangi parol (o‘zgartirmasangiz bo‘sh qoldiring)" : "Boshlang‘ich parol *" }}</label>
        <input id="pw" type="password" v-model="form.password" :required="!isEdit" minlength="8"
               autocomplete="new-password" placeholder="Kamida 8 belgi" />
      </div>

      <div class="field">
        <label for="role">Rol *</label>
        <select id="role" v-model="form.role" required>
          <option value="employee">Xodim: faqat o‘z topshiriqlari</option>
          <option value="manager">Rahbar: o‘z zanjiridagi topshiriqlar</option>
          <option value="superadmin">Super admin: hamma narsa</option>
        </select>
        <p class="muted small">Rolni faqat super admin o‘zgartiradi.</p>
      </div>

      <div v-if="isEdit" class="checks field">
        <label><input type="checkbox" v-model="form.is_active" /> Hisob faol (o‘chirilsa, tizimga kira olmaydi)</label>
      </div>

      <div class="actions">
        <button class="btn" type="submit" :disabled="saving">
          {{ saving ? "Saqlanmoqda…" : isEdit ? "O‘zgarishlarni saqlash" : "Xodimni qo‘shish" }}
        </button>
        <button class="btn ghost" type="button" @click="router.push('/xodimlar')">Bekor qilish</button>
      </div>
    </form>
  </div>
</template>
