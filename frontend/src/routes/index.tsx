import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/')({
  component: Index,
})

function Index() {
  return (
    <div className="container mx-auto p-4">
      <h1 className="text-3xl font-bold mb-4">HOMIQ Simulátor</h1>
      <p className="text-muted-foreground">
        Simulátor smart domácnosti — v príprave.
      </p>
    </div>
  )
}
