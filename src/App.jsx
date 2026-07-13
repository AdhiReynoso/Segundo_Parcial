import { useState, useEffect } from 'react'
import reactLogo from './assets/react.svg'
import viteLogo from './assets/vite.svg'
import heroImg from './assets/hero.png'
import 'bootstrap/dist/css/bootstrap.min.css';

import './App.css'
import { apiStocks } from './services/api';
import Saludo from './Saludo';



function App() {
    const [stocks, setStocks] = useState([]);
    
    // Manejo de errores
    const [error, setError] = useState(null);

    // 1. GET - Cargar datos al montar el componente
    useEffect(() => {
	apiStocks.getStockQuote()
	    .then(data => {
		console.log("Datos crudos de la API:", data);


		// Verificamos que la estructura contenga los arreglos esperados
            if (data && data.s === "ok" && Array.isArray(data.symbol)) {
                
                // Transformamos los arreglos paralelos en una lista de objetos
                const formattedStocks = data.symbol.map((sym, index) => {
                    return {
                        symbol: sym,
                        ask: data.ask[index],
                        askSize: data.askSize[index],
                        bid: data.bid[index],
                        bidSize: data.bidSize[index],
                        mid: data.mid[index],
                        last: data.last[index],
                        change: data.change[index],
                        changepct: data.changepct[index],
                        volume: data.volume[index],
                        updated: data.updated[index]
                    };
                });

                setStocks(formattedStocks); 
            }


		
	    }
		 )
	    .catch(err => setError(err.message));
    }, []);



    
    return (
	<div>
	    <div class="container mt-5">
		<h1 class="text-warning mb-3 text-center">TESVG Trading</h1>

		


		<div class="row">
		    {stocks.map(stock => (
			<div class="col-12 col-md-6 col-lg-3">

			    <div class="card shadow my-2">
				<div class="card-body">
				    <h4>
					Stock: {stock.symbol}  
				    </h4>
				    <strong class="text-muted">Precio ${stock.ask}</strong>
				</div>
				
			    </div>
			</div>
			
			
			
			
			
			
		    ))}
		</div>
	    </div>
    <Saludo/>
            <button> Clickme</button> 
	</div>

    )


}

export default App

