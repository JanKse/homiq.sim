import { createRootRoute, Outlet } from '@tanstack/react-router'
import { SidebarInset, SidebarProvider, SidebarTrigger } from '@/components/ui/sidebar'
import { AppSidebar } from '@/components/layout/app-sidebar'
import { Separator } from '@/components/ui/separator'
import { useSimulatorWebSocket } from '@/hooks/useSimulatorWebSocket'

export const Route = createRootRoute({
  component: RootLayout,
})

function RootLayout() {
  const { connected } = useSimulatorWebSocket()

  return (
    <SidebarProvider>
      <AppSidebar />
      <SidebarInset>
        <header className="flex h-12 shrink-0 items-center gap-2 border-b px-4">
          <SidebarTrigger className="-ml-1" />
          <Separator orientation="vertical" className="mr-2 !h-4" />
          <span className="text-sm font-medium">HOMIQ Simulátor</span>
          <div className="ml-auto flex items-center gap-1.5 text-xs">
            <span className={`size-2 rounded-full ${connected ? 'bg-green-500' : 'bg-red-500'}`} />
            <span className="text-muted-foreground">{connected ? 'Online' : 'Offline'}</span>
          </div>
        </header>
        <div className="flex-1 overflow-auto">
          <Outlet />
        </div>
      </SidebarInset>
    </SidebarProvider>
  )
}
