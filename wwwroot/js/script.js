const URL_PRODUCTOS = 'http://localhost:5001/api/productos';

function limpiar() {
    $('#productos').html("");
}

function getProducts() {
    limpiar();
    $.ajax({
        url: URL_PRODUCTOS,
        type: 'GET',
        cache: false,
        success: function (result) {
            $.each(result, function(index, producto) {
                // Ajustado para leer 'nombre_producto' tal cual está en tu PostgreSQL
                var itemHtml = `
                    <div class='col-12 col-sm-6 col-md-3'> 
                        <div class='card mb-4 shadow border-primary'>
                            <div class='card-body'>
                                <h4>${producto.nombre_producto}</h4>
                                <h5>Precio: $${producto.precio}</h5>
                            </div>
                            <div class='card-footer bg-white d-flex justify-content-end'>
                                <button class='btn btn-sm btn-outline-danger' onclick='eliminarProducto(${producto.id});'>
                                    Eliminar
                                </button>
                            </div>
                        </div>
                    </div>`;
                
                $('#productos').append(itemHtml);
            });
        },
        error: function() {
            $('#productos').html(`
                <div class="alert alert-danger w-100 text-center">
                    El microservicio de Productos está apagado o fuera de servicio.
                </div>
            `);
        }
    });
}

function agregarProducto() {
    let nombreInput = $('#nombreProducto').val();
    let precioInput = $('#precioProducto').val();

    if(!nombreInput || !precioInput) {
        alert("Por favor, llena todos los campos.");
        return;
    }

    // El objeto se envía con la llave 'nombre_producto' para que Flask lo reciba bien
    let nuevoProducto = {
        nombre_producto: nombreInput,
        precio: parseFloat(precioInput) 
    };

    $.ajax({
        url: URL_PRODUCTOS,
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(nuevoProducto),
        success: function(resultado) {
            alert('Producto agregado con éxito');
            $('#nombreProducto').val('');
            $('#precioProducto').val('');
            getProducts();
        },
        error: function() {
            alert('Error al conectar con el servidor de productos.');
        }
    });
}

function eliminarProducto(productId) {
    // Si tu backend maneja eliminación, apuntará a /api/productos/id
    let url = `${URL_PRODUCTOS}/${productId}`;
    
    $.ajax({
        url: url,
        type: 'DELETE',
        success: function(resultado) {
            limpiar();
            getProducts();
        },
        error: function(error) {
            console.error('Hubo un error al eliminar:', error);
            alert('No se pudo eliminar el producto (verifica si tu backend soporta DELETE).');
        }
    });
}
