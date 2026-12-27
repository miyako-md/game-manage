<script>
import { h } from 'vue'
import { renderRoleProgress } from './role-progress.js'

export default {
  name: 'RoleProgress',
  props: { view: { type: Object, default: null } },
  setup(props) {
    return () => renderRoleProgress(h, props.view)
  },
}
</script>
