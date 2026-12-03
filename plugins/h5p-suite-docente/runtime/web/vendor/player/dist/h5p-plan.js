/*! @missing-elements/h5p-offline-player 1.6.0. Copyright (c) 2026 missing-elements. MIT (https://github.com/missing-elements/h5p-offline-player/blob/main/LICENSE). */

// src/shared/content-libraries.ts
function librariesNamedIn(params) {
  const found = /* @__PURE__ */ new Map();
  const walk = (value, depth) => {
    if (depth > 64 || !value || typeof value !== "object") return;
    if (Array.isArray(value)) {
      for (const item of value) walk(item, depth + 1);
      return;
    }
    const library = value.library;
    if (typeof library === "string") {
      const match = /^([A-Za-z0-9_.-]+) (\d+)\.(\d+)$/.exec(library);
      if (match && !found.has(match[1])) {
        found.set(match[1], { machineName: match[1], majorVersion: Number(match[2]), minorVersion: Number(match[3]) });
      }
    }
    for (const child of Object.values(value)) walk(child, depth + 1);
  };
  walk(params, 0);
  return [...found.values()];
}
function addonPatterns(library) {
  const types = library?.addTo?.content?.types;
  if (!Array.isArray(types)) return [];
  const patterns = [];
  for (const type of types) {
    const source = type?.text?.regex;
    if (typeof source !== "string" || source.length < 2) continue;
    const delimiter = source[0];
    if (/[\p{L}\p{N}\\\s([{<]/u.test(delimiter)) continue;
    const end = source.lastIndexOf(delimiter);
    const flags = source.slice(end + 1);
    if (end < 1 || /[^imsu]/.test(flags)) continue;
    try {
      patterns.push(new RegExp(source.slice(1, end), flags));
    } catch {
    }
  }
  return patterns;
}
function textMatches(params, patterns) {
  const walk = (value, depth) => {
    if (typeof value === "string") return patterns.some((pattern) => pattern.test(value));
    if (depth > 64 || !value || typeof value !== "object") return false;
    return Object.values(value).some((child) => walk(child, depth + 1));
  };
  return patterns.length > 0 && walk(params, 0);
}
function dependenciesIn(value) {
  const dependencies = value?.preloadedDependencies;
  if (!Array.isArray(dependencies)) return [];
  const version = (part) => typeof part === "number" || typeof part === "string" && /^\d+$/.test(part);
  return dependencies.filter(
    (dependency) => typeof dependency?.machineName === "string" && version(dependency.majorVersion) && version(dependency.minorVersion)
  );
}

// src/shared/library-folders.ts
function parseLibraryFolder(folder) {
  const match = /^(.+)-(\d+)\.(\d+)$/.exec(folder);
  if (!match) return null;
  return {
    machineName: match[1],
    major: Number(match[2]),
    minor: Number(match[3]),
    folder
  };
}
function indexLibraryFolders(entryNames) {
  const byName = /* @__PURE__ */ new Map();
  for (const name of entryNames) {
    const slash = name.indexOf("/");
    if (slash < 0 || name.slice(slash + 1) !== "library.json") continue;
    const parsed = parseLibraryFolder(name.slice(0, slash));
    if (!parsed) continue;
    const existing = byName.get(parsed.machineName);
    if (existing) existing.push(parsed);
    else byName.set(parsed.machineName, [parsed]);
  }
  return byName;
}
function libraryFolderNames(dependency) {
  return [
    `${dependency.machineName}-${dependency.majorVersion}.${dependency.minorVersion}`,
    dependency.machineName
  ];
}
function resolveLibraryFolder(available, dependency, downgrade = false) {
  const sameMajor = (available.get(dependency.machineName) ?? []).filter((candidate) => candidate.major === dependency.major);
  const satisfying = sameMajor.filter((candidate) => candidate.minor >= dependency.minor).sort((a, b) => a.minor - b.minor);
  if (satisfying.length > 0 || !downgrade) return satisfying[0]?.folder;
  return [...sameMajor].sort((a, b) => b.minor - a.minor)[0]?.folder;
}
function reachableFolder(dependency, names, available, downgrade = false) {
  return libraryFolderNames(dependency).find((folder) => names.has(`${folder}/library.json`)) ?? resolveLibraryFolder(
    available,
    {
      machineName: dependency.machineName,
      major: Number(dependency.majorVersion),
      minor: Number(dependency.minorVersion)
    },
    downgrade
  );
}
function findMissingLibraries(entryNames, manifest, downgrade = false) {
  const dependencies = manifest.preloadedDependencies;
  if (!Array.isArray(dependencies)) return [];
  const available = indexLibraryFolders(entryNames);
  return dependencies.filter((dependency) => reachableFolder(dependency, entryNames, available, downgrade) === void 0);
}
async function walkDependencies(roots, locate, read) {
  const missing = [];
  const found = [];
  const seen = /* @__PURE__ */ new Set();
  let level = [...roots];
  while (level.length > 0) {
    const next = [];
    await Promise.all(
      level.map(async (dependency) => {
        const key = libraryFolderNames(dependency)[0];
        if (seen.has(key)) return;
        seen.add(key);
        const located = locate(dependency);
        if (located === void 0) {
          missing.push(dependency);
          return;
        }
        const library = await read(located, dependency);
        found.push({ dependency, located, library });
        next.push(...dependenciesIn(library));
      })
    );
    level = next;
  }
  return { missing, found };
}

// src/shared/pack.ts
function packLibrariesIn(value) {
  if (!Array.isArray(value)) return [];
  const version = (part) => typeof part === "number" && Number.isInteger(part) && part >= 0;
  const kept = [];
  const dependencies = (list) => Array.isArray(list) ? list.filter(
    (dependency) => typeof dependency?.machineName === "string" && version(dependency.majorVersion) && version(dependency.minorVersion)
  ).map(({ machineName: name, majorVersion: major, minorVersion: minor }) => ({ machineName: name, majorVersion: major, minorVersion: minor })) : [];
  for (const entry of value) {
    if (!entry || typeof entry !== "object") continue;
    const { folder, machineName, majorVersion, minorVersion, patchVersion, preloadedDependencies, dynamicDependencies, editorDependencies, addTo, installOnly, size, sha256, url } = entry;
    if (typeof machineName !== "string" || !/^[A-Za-z0-9._-]+$/.test(machineName)) continue;
    if (!version(majorVersion) || !version(minorVersion) || !version(patchVersion)) continue;
    if (folder !== `${machineName}-${majorVersion}.${minorVersion}`) continue;
    if (!version(size) || typeof sha256 !== "string" || !/^[0-9a-f]{64}$/.test(sha256)) continue;
    if (typeof url !== "string" || !/^https?:\/\//.test(url)) continue;
    const preloaded = dependencies(preloadedDependencies);
    const dynamic = dependencies(dynamicDependencies);
    const editor = dependencies(editorDependencies);
    kept.push({
      folder,
      machineName,
      majorVersion,
      minorVersion,
      patchVersion,
      ...preloaded.length ? { preloadedDependencies: preloaded } : {},
      ...dynamic.length ? { dynamicDependencies: dynamic } : {},
      ...editor.length ? { editorDependencies: editor } : {},
      ...addTo !== void 0 ? { addTo } : {},
      ...installOnly === true ? { installOnly: true } : {},
      size,
      sha256,
      url
    });
  }
  return kept;
}

// src/sw/pack-plan.ts
async function ownLibraries(folders, read, readable) {
  const version = (part) => typeof part === "number" && Number.isInteger(part) && part >= 0 ? part : typeof part === "string" && /^\d+$/.test(part) ? Number(part) : null;
  const libraries = [];
  for (const folder of folders) {
    const parsed = parseLibraryFolder(folder);
    if (!read || readable && !readable(folder)) {
      libraries.push(
        parsed ? { folder, machineName: parsed.machineName, major: parsed.major, minor: parsed.minor, patch: null, dependencies: null } : { folder, machineName: folder, major: null, minor: null, patch: null, dependencies: null }
      );
      continue;
    }
    const library = await Promise.resolve().then(() => read(folder)).catch(() => null);
    const major = version(library?.majorVersion);
    const minor = version(library?.minorVersion);
    const machineName = library?.machineName;
    if (typeof machineName !== "string" || major === null || minor === null) continue;
    if (parsed ? parsed.machineName !== machineName || parsed.major !== major : folder !== machineName) continue;
    libraries.push({
      folder,
      machineName,
      major,
      minor,
      patch: version(library?.patchVersion) ?? 0,
      dependencies: dependenciesIn(library).map(({ machineName: name, majorVersion, minorVersion }) => ({
        machineName: name,
        majorVersion: Number(majorVersion),
        minorVersion: Number(minorVersion)
      }))
    });
  }
  return libraries;
}
function planPack(input) {
  const served = input.pack.filter((library) => !library.installOnly);
  const byLibrary = new Map(served.map((library) => [libraryKey(library.machineName, library.majorVersion), library]));
  const providedFolders = new Set(input.provided.map(({ folder }) => folder));
  const planned = /* @__PURE__ */ new Map();
  const superseded = [];
  const refreshed = [];
  let own = [...input.own];
  const supersede = (library, by) => {
    own = own.filter((each) => each !== library);
    superseded.push(library.folder);
    refreshed.push({ library: library.machineName, from: ownVersion(library), to: packVersion(by) });
  };
  const plan = (library) => {
    if (planned.has(library.folder) || providedFolders.has(library.folder)) return [];
    planned.set(library.folder, library);
    return (library.preloadedDependencies ?? []).map((dependency) => ({ dependency, fromContent: false }));
  };
  const queue = [];
  if (input.refresh) {
    for (const library of input.own) {
      if (library.patch === null || library.major === null) continue;
      const candidate = byLibrary.get(libraryKey(library.machineName, library.major));
      if (!candidate || !newer(candidate, library)) continue;
      if (input.provided.some((each) => each.machineName === library.machineName && each.major === library.major)) continue;
      supersede(library, candidate);
      queue.push(...plan(candidate));
    }
  }
  const satisfies = (version, dependency) => version.machineName === dependency.machineName && (version.major === null || version.major === dependency.majorVersion && version.minor !== null && version.minor >= dependency.minorVersion);
  const seen = /* @__PURE__ */ new Set();
  const resolve = () => {
    while (queue.length > 0) {
      const { dependency, fromContent } = queue.shift();
      const key = `${libraryKey(dependency.machineName, dependency.majorVersion)}.${dependency.minorVersion}:${fromContent}`;
      if (seen.has(key)) continue;
      seen.add(key);
      const carried = own.find((library) => satisfies(library, dependency));
      if (carried) {
        for (const each of carried.dependencies ?? []) queue.push({ dependency: each, fromContent: true });
        continue;
      }
      const ready = [...planned.values()].some(
        (library) => satisfies({ machineName: library.machineName, major: library.majorVersion, minor: library.minorVersion }, dependency)
      );
      if (ready || input.provided.some((library) => satisfies(library, dependency))) continue;
      if (fromContent && !input.fill) continue;
      const candidate = byLibrary.get(libraryKey(dependency.machineName, dependency.majorVersion));
      if (!candidate) continue;
      if (candidate.minorVersion < dependency.minorVersion) {
        if (!input.downgrade) continue;
        const here = [
          ...own.flatMap((library) => library.major === null || library.minor === null ? [] : [{ ...library, major: library.major, minor: library.minor }]),
          ...[...planned.values()].map((library) => ({ machineName: library.machineName, major: library.majorVersion, minor: library.minorVersion })),
          ...input.provided
        ].filter((library) => library.machineName === dependency.machineName && library.major === dependency.majorVersion);
        const newest = here.reduce((best, library) => !best || library.minor > best.minor ? library : best, void 0);
        if (newest && newest.minor >= candidate.minorVersion) {
          const carriedOlder = own.find((library) => library.machineName === newest.machineName && library.major === newest.major && library.minor === newest.minor);
          for (const each of carriedOlder?.dependencies ?? []) queue.push({ dependency: each, fromContent: true });
          continue;
        }
      }
      const older = own.find((library) => library.machineName === dependency.machineName && library.major === dependency.majorVersion);
      if (older) supersede(older, candidate);
      queue.push(...plan(candidate));
    }
  };
  queue.push(...input.roots.map((dependency) => ({ dependency, fromContent: true })));
  resolve();
  if (input.refresh || planned.size > 0) {
    for (const addon of served) {
      if (addon.addTo === void 0) continue;
      const present = (machineName) => machineName === addon.machineName;
      if (own.some((library) => present(library.machineName)) || input.provided.some((library) => present(library.machineName))) continue;
      if (!textMatches(input.params, addonPatterns({ addTo: addon.addTo }))) continue;
      queue.push(...plan(addon));
    }
    resolve();
  }
  if (planned.size === 0 && superseded.length === 0) return null;
  return {
    parts: [...planned.values()].map(({ folder, url, size, sha256 }) => ({ folder, url, size, sha256 })),
    superseded,
    refreshed
  };
}
function libraryKey(machineName, major) {
  return `${machineName} ${major}`;
}
function newer(candidate, library) {
  if (library.minor === null) return false;
  if (candidate.minorVersion !== library.minor) return candidate.minorVersion > library.minor;
  return candidate.patchVersion > (library.patch ?? Number.POSITIVE_INFINITY);
}
function ownVersion(library) {
  if (library.major === null) return "unknown";
  return `${library.major}.${library.minor}${library.patch === null ? "" : `.${library.patch}`}`;
}
function packVersion(library) {
  return `${library.majorVersion}.${library.minorVersion}.${library.patchVersion}`;
}
export {
  addonPatterns,
  dependenciesIn,
  findMissingLibraries,
  indexLibraryFolders,
  librariesNamedIn,
  libraryFolderNames,
  ownLibraries,
  packLibrariesIn,
  parseLibraryFolder,
  planPack,
  reachableFolder,
  resolveLibraryFolder,
  textMatches,
  walkDependencies
};
