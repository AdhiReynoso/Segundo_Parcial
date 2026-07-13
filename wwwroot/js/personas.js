const URL_PERSONAS = 'http://localhost:5002/api/personas';

function limpiar() {
    $('#personas').html("");
}

function getPeople() {
    limpiar();
    $.ajax({
        url: URL_PERSONAS,
        type: 'GET',
        cache: false,
        success: function (result) {
            $.each(result, function(index, persona) {
                // Ajustado para leer 'primer_apellido' y 'segundo_apellido' de tu PostgreSQL
                let segApellido = persona.segundo_apellido ? persona.segundo_apellido : '';
                
                var itemHtml = `
                    <div class='col-12 col-sm-6 col-md-3'> 
                        <div class='card mb-4 text-muted shadow'>
                            <div class='card-body'>
                                <h5>Nombre: ${persona.nombre}</h5>
                                <h5>A. Paterno: ${persona.primer_apellido}</h5>
                                <h5>A. Materno: ${segApellido}</h5>
                            </div>
                            <div class='card-footer bg-white d-flex justify-content-end'>
                                <button class='btn btn-sm btn-outline-danger' onclick='eliminarPersona(${persona.id});'>
                                    Eliminar
                                </button>
                            </div>
                        </div>
                    </div>`;
                
                $('#personas').append(itemHtml);
            });
        },
        error: function() {
            $('#personas').html(`
                <div class="alert alert-danger w-100 text-center">
                    El microservicio de Personas está apagado o fuera de servicio.
                </div>
            `);
        }
    });
}

function agregarPersona() {
    let nombreInput = $('#nombre').val();
    let apaternoInput = $('#apaterno').val();
    let amaternoInput = $('#amaterno').val();

    // Corregido el error de la variable que faltaba de validar bien
    if(!nombreInput || !apaternoInput) {
        alert("Por favor, llena los campos obligatorios (Nombre y Apellido Paterno).");
        return;
    }

    // Las llaves coinciden exactamente con lo que espera tu app.py de Flask en el POST
    let nuevaPersona = {
        nombre: nombreInput,
        primer_apellido: apaternoInput,
        segundo_apellido: amaternoInput
    };

    $.ajax({
        url: URL_PERSONAS,
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(nuevaPersona),
        success: function(resultado) {
            alert('Registro agregado con éxito');
            $('#nombre').val('');
            $('#apaterno').val('');
            $('#amaterno').val('');
            getPeople();
        },
        error: function() {
            alert('Error al conectar con el servidor de personas.');
        }
    });
}

function eliminarPersona(personaId) {
    let url = `${URL_PERSONAS}/${personaId}`;
    
    $.ajax({
        url: url,
        type: 'DELETE',
        success: function(resultado) {
            limpiar();
            getPeople();
        },
        error: function(error) {
            console.error('Hubo un error al eliminar:', error);
            alert('No se pudo eliminar la persona.');
        }
    });
}
