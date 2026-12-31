let cb=null;export const getAuth=()=>({get currentUser(){return window.__user===null?null:{uid:'u1',getIdToken:async()=>'token-falso'}}});
export const onAuthStateChanged=(a,f)=>{cb=f;setTimeout(()=>f(window.__user===undefined?{uid:'u1',email:window.__owner||'dueno@ejemplo.com'}:window.__user),50)};
export const signInWithEmailAndPassword=async()=>{};export const createUserWithEmailAndPassword=async(a,e)=>({user:{uid:'emp'+Date.now(),email:e}});
export const sendPasswordResetEmail=async()=>{};export const signOut=async()=>{};
export const updatePassword=async()=>{};
