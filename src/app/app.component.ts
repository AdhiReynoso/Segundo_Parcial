import { Component, signal, inject, OnInit } from '@angular/core';
import { RouterOutlet } from '@angular/router';
// Importamos nuestro servicio y la interfaz Products desde la ruta correcta
import { Api, Products } from './services/api.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css'
})
export class AppComponent implements OnInit {
  
  protected readonly title = signal('proyecto_angular');
  // Aquí se agrega el servicio a nuestro componente
  private readonly apiService = inject(Api);  
  
  // Variable reactiva (signal) para almacenar la lista de productos
  productList = signal<Products[]>([]);

  /**
   * Se ejecuta al cargar el componente
   */
  ngOnInit(): void {
    // Se invoca al método para traer los productos inicialmente
    this.getProducts();
  }

  /**
   * Obtiene los productos desde la API
   */
  getProducts() {
    this.apiService.getProducts().subscribe({
      next: (data) => {
        this.productList.set(data);        
        console.log(data);
      },
      error: (err) => console.error('Error en GET:', err)
    });
  }

  /**
   * Elimina un producto por ID
   */
  deleteProduct(id: number) {
    this.apiService.deleteProduct(id).subscribe({
      next: (data) => {
        // Volvemos a cargar la lista para ver los cambios
        this.getProducts();
      },
      error: (err) => console.error('Error en DELETE:', err)
    });
  }
}
