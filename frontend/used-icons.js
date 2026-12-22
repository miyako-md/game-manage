import { readFileSync } from 'node:fs'

const IMPORT = /import\s*\{([^}]+)\}\s*from\s*['"]@lucide\/vue['"];?/g

/** Icon name → file, read from the package's own export list (names have aliases, so they cannot be guessed). */
export function iconFiles(exportList) {
  const files = new Map()
  for (const [, names, file] of exportList.matchAll(/export \{([^}]+)\} from '\.\/(icons\/[^']+)'/g))
    for (const [, name] of names.matchAll(/default as (\w+)/g)) files.set(name, file)
  return files
}

export function importUsedIcons(code, files) {
  return code.replace(IMPORT, (_, list) => list.split(',').map(entry => entry.trim()).filter(Boolean).map(entry => {
    const [name, local = name] = entry.split(/\s+as\s+/)
    if (!files.has(name)) throw new Error(`Unknown icon ${name} from @lucide/vue`)
    return `import ${local} from '@lucide/vue/dist/esm/${files.get(name)}';`
  }).join(''))
}

/**
 * Point each icon import at its own file. Going through the package entry makes the build read more
 * than 2000 icon modules, which costs about 80 MB of the memory the server allows for a build.
 */
export function usedIcons(entry) {
  let files
  return { name: 'used-icons', enforce: 'post', transform(code, id) {
    if (id.includes('node_modules') || !code.includes('@lucide/vue')) return
    files ??= iconFiles(readFileSync(entry, 'utf8'))
    return { code: importUsedIcons(code, files), map: null }
  } }
}
