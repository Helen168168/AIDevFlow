import { defineStore } from 'pinia'
import { ref } from 'vue'
import type {
  RouteLocationNormalizedLoaded,
  RouteMeta,
  RouteParams,
  LocationQuery,
} from 'vue-router'

export interface TagView {
  path: string
  fullPath: string
  name?: string
  title: string
  meta: RouteMeta
  query: LocationQuery
  params: RouteParams
}

function toTagView(route: RouteLocationNormalizedLoaded): TagView {
  return {
    path: route.path,
    fullPath: route.fullPath,
    name: typeof route.name === 'string' ? route.name : undefined,
    title: String(route.meta.title ?? route.name ?? route.path),
    meta: { ...route.meta },
    query: { ...route.query },
    params: { ...route.params },
  }
}

export const useTagsViewStore = defineStore('tagsView', () => {
  const visitedViews = ref<TagView[]>([])
  const cachedViews = ref<string[]>([])

  function addView(route: RouteLocationNormalizedLoaded): void {
    const view = toTagView(route)
    const index = visitedViews.value.findIndex((item) => item.path === view.path)

    if (index >= 0) {
      visitedViews.value[index] = view
    } else {
      visitedViews.value.push(view)
    }

    if (!route.meta.noCache && view.name && !cachedViews.value.includes(view.name)) {
      cachedViews.value.push(view.name)
    }
  }

  function removeView(path: string): void {
    const view = visitedViews.value.find((item) => item.path === path)
    visitedViews.value = visitedViews.value.filter((item) => item.path !== path)

    if (view?.name) {
      cachedViews.value = cachedViews.value.filter((name) => name !== view.name)
    }
  }

  function removeOtherViews(path: string): void {
    const keep = visitedViews.value.filter(
      (item) => (item.meta.affix ?? false) || item.path === path,
    )
    visitedViews.value = keep
    cachedViews.value = keep.flatMap((item) => (item.name && !item.meta.noCache ? [item.name] : []))
  }

  function removeAllViews(): void {
    const affixViews = visitedViews.value.filter((item) => item.meta.affix)
    visitedViews.value = affixViews
    cachedViews.value = affixViews.flatMap((item) =>
      item.name && !item.meta.noCache ? [item.name] : [],
    )
  }

  function removeLeftViews(path: string): void {
    const index = visitedViews.value.findIndex((item) => item.path === path)
    if (index < 0) {
      return
    }

    const removable = visitedViews.value
      .slice(0, index)
      .filter((item) => !item.meta.affix)
      .map((item) => item.path)
    removable.forEach(removeView)
  }

  function removeRightViews(path: string): void {
    const index = visitedViews.value.findIndex((item) => item.path === path)
    if (index < 0) {
      return
    }

    const removable = visitedViews.value
      .slice(index + 1)
      .filter((item) => !item.meta.affix)
      .map((item) => item.path)
    removable.forEach(removeView)
  }

  return {
    visitedViews,
    cachedViews,
    addView,
    removeView,
    removeOtherViews,
    removeAllViews,
    removeLeftViews,
    removeRightViews,
  }
})
